import base64
from odoo import models, exceptions
from ..utils.pdf_signer_utils import sign_pdf_pades

class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        pdf_generado, tipo_salida = super()._render_qweb_pdf(report_ref, res_ids, data)

        if not self.env.context.get("firma_electronica_confirmed"):
            return pdf_generado, tipo_salida

        certificado_id = self.env.context.get("firma_electronica_certificado_id")
        pin = self.env.context.get("firma_electronica_pin")

        asignacion = self.env["firma.usuario.certificado"].sudo().search([
            ("user_id", "=", self.env.user.id),
            ("certificado_id", "=", certificado_id),
        ], limit=1)

        if not asignacion:
            raise exceptions.AccessDenied("No tienes asignado este certificado.")

        asignacion.validar_acceso(pin)

        try:
            certificado = asignacion.certificado_id
            pdf_firmado = sign_pdf_pades(
                pdf_bytes=pdf_generado,
                pfx_bytes=certificado.action_get_pfx_bytes(),
                passphrase=certificado.password_maestra,
                user_name=self.env.user.name
            )
        except Exception as error:
            raise exceptions.UserError(f"Error al firmar el PDF: {str(error)}")

        self.env["firma.electronica"].sudo().create({
            "name": f"Firmado: {report_ref}",
            "documento": base64.b64encode(pdf_firmado),
        })

        return pdf_firmado, tipo_salida