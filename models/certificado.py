# -*- coding: utf-8 -*-
import base64
import logging
from odoo import api, exceptions, fields, models

try:
    from cryptography.hazmat.primitives.serialization import pkcs12
except Exception:
    pkcs12 = None

_logger = logging.getLogger(__name__)

EXTENSIONES_CERTIFICADO_PERMITIDAS = ('.p12', '.pfx')

class FirmaCertificado(models.Model):
    _name = 'firma.certificado'
    _description = 'Certificados Digitales'

    name = fields.Char(string='Alias', required=True)
    archivo = fields.Binary(string='Archivo', required=True)
    nombre_archivo = fields.Char(string='Nombre Interno de Archivo')
    password_maestra = fields.Char(string='Contraseña Maestra')
    fecha_caducidad = fields.Date(string='Fecha de Caducidad', readonly=True, copy=False)
    tipo = fields.Selection([
        ('empresa', 'Certificado de Empresa'),
        ('personal', 'Certificado Personal')
    ], string='Tipo', default='personal', required=True)

    @staticmethod
    def _es_nombre_archivo_valido(nombre_archivo):
        return bool(nombre_archivo and nombre_archivo.lower().endswith(EXTENSIONES_CERTIFICADO_PERMITIDAS))

    def _cargar_certificado_x509(self, contrasena):
        self.ensure_one()
        if not self.archivo:
            raise exceptions.ValidationError("Debes cargar un archivo .p12 o .pfx antes de validar.")
        if pkcs12 is None:
            raise exceptions.UserError(
                "No se puede leer el certificado porque falta la dependencia 'cryptography'."
            )

        contrasena_bytes = contrasena.encode('utf-8') if contrasena else None
        try:
            _, certificado_x509, _ = pkcs12.load_key_and_certificates(
                base64.b64decode(self.archivo),
                contrasena_bytes,
            )
        except Exception as error:
            raise exceptions.ValidationError(
                "Contraseña incorrecta o certificado inválido."
            ) from error

        if not certificado_x509:
            raise exceptions.ValidationError("No se encontró un certificado válido en el archivo cargado.")
        return certificado_x509

    def _obtener_fecha_caducidad_desde_cert(self, certificado_x509):
        fecha_caducidad = getattr(certificado_x509, 'not_valid_after_utc', None) or certificado_x509.not_valid_after
        return fields.Date.to_date(fecha_caducidad)

    def action_open_password_wizard(self):
        self.ensure_one()
        if not self.archivo:
            raise exceptions.UserError("Primero debes cargar el archivo del certificado.")

        return {
            'type': 'ir.actions.act_window',
            'name': 'Validar contraseña del certificado',
            'res_model': 'firma.certificado.password.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('l10n_firma_electronica.view_firma_certificado_password_wizard_form').id,
            'target': 'new',
            'context': {
                'default_certificado_id': self.id,
            },
        }

    def action_validate_password(self):
        self.ensure_one()
        if not self.password_maestra:
            raise exceptions.ValidationError("Debes introducir la contraseña antes de validar.")
        self.action_set_password_and_expiry(self.password_maestra)
        return True

    def action_set_password_and_expiry(self, contrasena):
        self.ensure_one()
        certificado_x509 = self._cargar_certificado_x509(contrasena)
        self.write({
            'password_maestra': contrasena,
            'fecha_caducidad': self._obtener_fecha_caducidad_desde_cert(certificado_x509),
        })
        return True

    @api.constrains('nombre_archivo')
    def _validar_extension_archivo(self):
        for certificado in self:
            if certificado.nombre_archivo and not self._es_nombre_archivo_valido(certificado.nombre_archivo):
                raise exceptions.ValidationError(
                    "Solo se permiten certificados con extensión .p12 o .pfx."
                )

    def _actualizar_fecha_caducidad(self):
        for certificado in self:
            if not certificado.archivo or not certificado.password_maestra:
                certificado.fecha_caducidad = False
                continue
            certificado_x509 = certificado._cargar_certificado_x509(certificado.password_maestra)
            certificado.fecha_caducidad = certificado._obtener_fecha_caducidad_desde_cert(certificado_x509)

    @api.model_create_multi
    def create(self, lista_valores):
        for valores in lista_valores:
            nombre_archivo = valores.get('nombre_archivo')
            if nombre_archivo and not self._es_nombre_archivo_valido(nombre_archivo):
                raise exceptions.ValidationError(
                    "Solo se permiten certificados con extensión .p12 o .pfx."
                )

        certificados = super().create(lista_valores)
        return certificados

    def write(self, valores):
        nombre_archivo = valores.get('nombre_archivo')
        if nombre_archivo and not self._es_nombre_archivo_valido(nombre_archivo):
            raise exceptions.ValidationError(
                "Solo se permiten certificados con extensión .p12 o .pfx."
            )

        if 'archivo' in valores and 'password_maestra' not in valores:
            valores['password_maestra'] = False
            valores['fecha_caducidad'] = False

        resultado = super().write(valores)
        if valores.get('password_maestra'):
            self._actualizar_fecha_caducidad()
        return resultado

    @api.onchange('archivo', 'nombre_archivo')
    def _onchange_archivo_certificado(self):
        if self.nombre_archivo and not self._es_nombre_archivo_valido(self.nombre_archivo):
            raise exceptions.ValidationError(
                "Solo se permiten certificados con extensión .p12 o .pfx."
            )

        self.password_maestra = False
        self.fecha_caducidad = False

    def action_get_pfx_bytes(self):
        self.ensure_one()
        if not self.archivo:
            raise exceptions.UserError("El certificado no tiene archivo adjunto.")
        return base64.b64decode(self.archivo)

class FirmaUsuarioCertificado(models.Model):
    _name = 'firma.usuario.certificado'
    _description = 'Asignación de Certificados'

    user_id = fields.Many2one('res.users', string='Usuario', required=True, ondelete='cascade')
    certificado_id = fields.Many2one('firma.certificado', string='Certificado', required=True)
    pin_asignado = fields.Char(string='PIN para este Usuario', required=True)

    def validar_acceso(self, pin_enviado):
        self.ensure_one()
        if self.pin_asignado != pin_enviado:
            raise exceptions.AccessDenied("PIN incorrecto o acceso denegado.")
        return True

class ResUsers(models.Model):
    _inherit = 'res.users'

    firma_certificado_ids = fields.One2many(
        'firma.usuario.certificado', 'user_id', string='Certificados de Firma')

    @api.model
    def get_my_certificates(self):
        usuario_actual = self.env.user
        asignaciones_usuario = self.env['firma.usuario.certificado'].sudo().search([
            ('user_id', '=', usuario_actual.id)
        ])

        _logger.debug(
            "Usuario %s (%s) tiene %s certificados asignados",
            usuario_actual.name,
            usuario_actual.id,
            len(asignaciones_usuario),
        )

        certificados_disponibles = []
        for asignacion in asignaciones_usuario:
            certificados_disponibles.append({
                'id': asignacion.certificado_id.id,
                'name': asignacion.certificado_id.name,
                'tipo': asignacion.certificado_id.tipo,
            })

        return certificados_disponibles