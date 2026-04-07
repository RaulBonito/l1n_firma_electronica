/** @odoo-module **/
import { registry } from "@web/core/registry";
import { FirmaElectronicaDialog } from "@l10n_firma_electronica/js/firma_dialog";

const firmaElectronicaHandler = async (action, options, env) => {
    if (action.report_type !== 'qweb-pdf') {
        return;
    }

    const resultado = await new Promise((resolve) => {
        env.services.dialog.add(FirmaElectronicaDialog, { onResult: resolve });
    });

    if (!resultado || !resultado.confirmed) {
        if (resultado && resultado.skipFirma) {
            return;
        }
        if (options.onClose) {
            options.onClose();
        }
        return true; 
    }

    const contexto = {
        ...(action.context || {}),
        ...(options.context || {}),
        firma_electronica_confirmed: true,
        firma_electronica_certificado_id: resultado.certificado_id,
        firma_electronica_pin: resultado.pin,
    };

    action.context = contexto;
    options.context = contexto;
    return;
};

registry.category("ir.actions.report handlers").add(
    "l10n_firma_electronica_handler", firmaElectronicaHandler, { sequence: 1 }
);