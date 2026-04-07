import io
import logging
from pyhanko.sign import signers
from pyhanko.sign.fields import SigFieldSpec, SigSeedSubFilter
from pyhanko.sign.signers.pdf_signer import PdfSignatureMetadata
from pyhanko.pdf_utils import generic
from pyhanko.pdf_utils.generic import pdf_name
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign.timestamps import HTTPTimeStamper

_logger = logging.getLogger(__name__)

def sign_pdf_pades(pdf_bytes, pfx_bytes, passphrase, user_name):
    """
    Firma un PDF en formato PAdES-B-T usando el servicio gratuito de FreeTSA.
    """
    try:
        TSA_URL = "https://freetsa.org/tsr"

        escritor_pdf = IncrementalPdfFileWriter(io.BytesIO(pdf_bytes))
        _asegurar_campos_formulario(escritor_pdf)

        contrasena_bytes = passphrase.encode("utf-8") if passphrase else None

        # 1. Cargar el firmante desde el PFX
        try:
            firmante = signers.SimpleSigner.load_pkcs12_data(
                pkcs12_bytes=pfx_bytes,
                passphrase=contrasena_bytes,
            )
        except TypeError as error:
            if "other_certs" not in str(error):
                raise
            firmante = signers.SimpleSigner.load_pkcs12_data(
                pkcs12_bytes=pfx_bytes,
                passphrase=contrasena_bytes,
                other_certs=None,
            )

        # 2. Configurar el sellado de tiempo gratuito (FreeTSA)
        tst_client = HTTPTimeStamper(url=TSA_URL)

        metadatos_firma = PdfSignatureMetadata(
            field_name="Firma1",
            subfilter=SigSeedSubFilter.PADES,
            reason="Firma Electrónica Certificada",
            location="Odoo",
            name=user_name,
        )

        # 3. Proceso de firma con incrustación de Timestamp
        flujo_salida = signers.sign_pdf(
            escritor_pdf,
            signature_meta=metadatos_firma,
            signer=firmante,
            timestamper=tst_client, 
            new_field_spec=SigFieldSpec(
                sig_field_name="Firma1",
                on_page=-1, 
                box=(360, 20, 560, 90),
            ),
        )
        
        _logger.info("Firma PAdES-B-T generada exitosamente con FreeTSA.")
        return flujo_salida.read()

    except Exception as error:
        _logger.error("Error en proceso de firma PAdES-B-T: %s", error)
        raise

def _asegurar_campos_formulario(escritor_pdf):
    raiz_documento = escritor_pdf.root
    if '/AcroForm' not in raiz_documento:
        formulario = generic.DictionaryObject()
        raiz_documento[pdf_name('/AcroForm')] = escritor_pdf.add_object(formulario)
        formulario[pdf_name('/Fields')] = generic.ArrayObject()
        escritor_pdf.update_root()
    else:
        formulario = raiz_documento['/AcroForm']
        if '/Fields' not in formulario:
            formulario[pdf_name('/Fields')] = generic.ArrayObject()
            escritor_pdf.update_container(formulario)