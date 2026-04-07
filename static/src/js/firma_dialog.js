/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

export class FirmaElectronicaDialog extends Component {
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            certificados: [],
            certificadoSeleccionado: null,
            pinIngresado: "",
            cargando: true,
        });

        onWillStart(async () => {
            try {
                const certificados = await this.orm.call(
                    "res.users",
                    "get_my_certificates",
                    []
                );

                this.state.certificados = certificados || [];

                if (this.state.certificados.length > 0) {
                    this.state.certificadoSeleccionado = this.state.certificados[0];
                }
            } catch (error) {
                this.notification.add(_t("No se pudieron cargar los certificados asignados."), { type: "danger" });
            } finally {
                this.state.cargando = false;
            }
        });
    }

    seleccionarCertificado(certificado) {
        this.state.certificadoSeleccionado = certificado;
        this.state.pinIngresado = "";
    }

    confirmar() {
        const certificado = this.state.certificadoSeleccionado;
        if (!certificado) {
            return;
        }

        if (!this.state.pinIngresado) {
            this.notification.add(_t("Introduce el PIN de seguridad."), { type: 'warning' });
            return;
        }

        this.props.close();
        this.props.onResult({
            confirmed: true,
            certificado_id: certificado.id,
            pin: this.state.pinIngresado,
        });
    }

    imprimirSinFirmar() {
        this.props.close();
        this.props.onResult({ confirmed: false, skipFirma: true });
    }

    cancelar() {
        this.props.close();
        this.props.onResult({ confirmed: false });
    }
}
FirmaElectronicaDialog.template = "l10n_firma_electronica.FirmaElectronicaDialog";
FirmaElectronicaDialog.components = { Dialog };