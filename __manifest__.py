# l10n_firma_electronica/__manifest__.py
{
    'name': 'Firma Digital con Certificado',
    'version': '17.0.1.0.1',
    'category': 'Tools',
    'summary': 'Firma digital de documentos mediante certificado electrónico',
    'description': """
        Permite firmar documentos utilizando certificados electrónicos (FNMT, DNIe, etc.).

        Características:
            - Firma digital basada en certificado
            - Garantía de integridad del documento
            - Autenticación del firmante
            - Validez legal (firma electrónica avanzada)
            - Gestión de certificados
        """,
    'author': 'Raúl Bonito Vázquez',
    'depends': ['base', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'views/certificado_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'l10n_firma_electronica/static/src/xml/firma_dialog.xml',
            'l10n_firma_electronica/static/src/js/firma_dialog.js',
            'l10n_firma_electronica/static/src/js/firma_handler.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'sequence': -100,
}
