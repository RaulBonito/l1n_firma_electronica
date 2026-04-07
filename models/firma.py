# -*- coding: utf-8 -*-
from odoo import models, fields

class FirmaElectronica(models.Model):
    _name = 'firma.electronica'
    _description = 'Firma Electrónica'
    
    name = fields.Char(string='Nombre')
    documento = fields.Binary(string='Documento')
    fecha_firma = fields.Datetime(string='Fecha de Firma', default=fields.Datetime.now)
