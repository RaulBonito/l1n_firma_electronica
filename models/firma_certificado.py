import base64
from odoo import models, fields, exceptions

class FirmaCertificado(models.Model):
    _name = "firma.certificado"
    _description = "Certificado Digital"

    archivo = fields.Binary("Archivo .p12/.pfx")
    password_maestra = fields.Char("Contraseña del certificado")

    def action_get_pfx_bytes(self):
        """Devuelve el certificado en bytes, decodificando el binario de Odoo."""
        self.ensure_one()
        if not self.archivo:
            raise exceptions.UserError("El certificado no tiene archivo adjunto.")
        return base64.b64decode(self.archivo)

class FirmaUsuarioCertificado(models.Model):
    _name = "firma.usuario.certificado"

    user_id = fields.Many2one('res.users')
    certificado_id = fields.Many2one('firma.certificado')
    pin_asignado = fields.Char("PIN de Seguridad")

    def validar_acceso(self, pin_ingresado):
        self.ensure_one()
        if self.pin_asignado != pin_ingresado:
            raise exceptions.AccessDenied("PIN incorrecto o acceso denegado.")
        return True