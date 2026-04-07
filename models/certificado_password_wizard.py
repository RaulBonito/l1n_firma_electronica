# -*- coding: utf-8 -*-
from odoo import models, fields, exceptions


class FirmaCertificadoPasswordWizard(models.TransientModel):
    _name = 'firma.certificado.password.wizard'
    _description = 'Validar contraseña de certificado'

    certificado_id = fields.Many2one('firma.certificado', string='Certificado', required=True, readonly=True)
    contrasena = fields.Char(string='Contraseña del Certificado', required=True, password=True)

    def action_confirmar(self):
        self.ensure_one()
        if not self.certificado_id.archivo:
            raise exceptions.ValidationError('Primero debes cargar un archivo .p12 o .pfx.')

        self.certificado_id.action_set_password_and_expiry(self.contrasena)
        return {'type': 'ir.actions.act_window_close'}
