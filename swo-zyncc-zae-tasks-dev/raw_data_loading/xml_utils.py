# %%
from lxml import etree

from raw_data_loading.exceptions import InvalidSyntaxError

NAMESPACE_MAPPINGS = {
    # Generic
    'http://www.w3.org/1999/XMLSchema': 'w3_xs',
    'http://www.w3.org/1999/XMLSchema-instance': 'w3_xsi',
    'http://www.w3.org/1999/XSL/Format': 'w3_xsl_format',
    'http://www.w3.org/2001/XMLSchema': 'w3_xs',
    'http://www.w3.org/2001/XMLSchema-instance': 'w3_xsi',
    'http://www.w3.org/ns/widgets': 'w3_widgets',
    # Weblogic
    'http://xmlns.oracle.com/weblogic/domain': 'wl_dom',
    'http://xmlns.oracle.com/weblogic/domain-registry': 'wl_dre',
    'http://xmlns.oracle.com/weblogic/security': 'wl_sec',
    'http://xmlns.oracle.com/weblogic/security/wls': 'wl_wls',
    'http://www.bea.com/ns/weblogic/90/domain': 'wl_dom',
    'http://www.bea.com/ns/weblogic/90/security': 'wl_sec',
    'http://www.bea.com/ns/weblogic/90/security/wls': 'wl_wls',
    'http://www.bea.com/ns/weblogic/90/security/extension': 'wl_ext',
    'http://www.bea.com/ns/weblogic/920/domain': 'wl_dom',
    # registry (version >=12.1.2)
    'http://xmlns.oracle.com/cie/gdr/rgy': 'cie_rgy',
    'http://xmlns.oracle.com/cie/gdr/nfo': 'cie_nfo',
    'http://xmlns.oracle.com/cie/gdr/dei': 'cie_dei',
    'http://www.bea.com/ns/cie/gpr': 'cie_gpr',
    # opmn
    'http://www.oracle.com/ias-instance': 'ias',
    'http://www.oracle.com/iAS/EMComponent/ojdl': 'ias_logs',
    # Unused, non-oracle registry file
    'http://www.evolus.vn/Namespace/Pencil': 'namespace_pencil',
    'http://wwwin.cisco.com/2009/ICMRegXMLSchema': 'icmregxmlschema',
    'urn:oasis:names:tc:entity:xmlns:xml:catalog': 'oasis_solaris',
    'http://v8.1c.ru/8.2/addin/registry': 'addin_registry',
    'http://ws.apache.org/ns/synapse': 'apache_synapse',
    'http://mapping.word.org/2012/template': 'word_template',
    # Unused, non-weblogic config file
    '*': 'asterisk',
    'http://xml.avaya.com/schemas/cpcoretestapp': 'avaya_cpcore',
    'http://anonsvn.labs.jboss.com/labs/jbossesb/trunk/product/etc/schemas/xml/jbossesb-1.0.1.xsd': 'jbossebs',
    'http://cfgsvc.rssx.hp.com/cfg/': 'hp_rssx',
    'http://code.alibabatech.com/schema/dubbo': 'alibaba_tech_dubbo',
    'http://cordova.apache.org/ns/1.0': 'cordova_ns',
    'http://doctrine-project.org/schemas/migrations/configuration': 'dp_config',
    'http://guidewire.com/config': 'guidewire',
    'http://guidewire.com/xml': 'guidewire',
    'http://www.omg.org/XMI': 'xmi',  # xml metadata interchange
    'http://phonegap.com/ns/1.0': 'phonegap_ns',
    'http://ptc.com/wt/adapter/event/config': 'ptc_config',
    'http://schemas.microsoft.com/appv/2010/deploymentconfiguration': 'ms_deployment_config',
    'http://schemas.microsoft.com/exchange/2004/02/formsregistry.xsd': 'ms_exchange',
    'http://schemas.microsoft.com/powershell/2004/04': 'ms_powershell',
    'http://schemas.microsoft.com/SharePoint/2009/spmetal': 'ms_sharepoint',
    'http://tempuri.org/config.xsd': 'tempuri',
    'http://vanderlande.com/spec/termite': 'vanderlande_termite',
    'http://www.aia-itp.com/3.1/interact': 'aia_itp',
    'http://www.aia.com/schema/config': 'aia',
    'http://www.cgu.com.au/Model/Config': 'cgu',
    'http://www.enterprise-architecture.org/essential/importutility/common': 'ea_common',
    'http://www.enterprise-architecture.org/essential/importutility/config': 'ea_config',
    'http://www.gresham-computing.com/ctc/launcher': 'gresham_computing',
    'http://www.fineos.com/XMLSchema/ta': 'fineos_ta',
    'http://www.ibm.com/websphere/appserver/schemas/6.0/nodecompregistry.xmi': 'ibm_websphere_node',
    'http://www.ibm.com/websphere/appserver/schemas/6.0/cellcompregistry.xmi': 'ibm_websphere_cell',
    'http://www.infocamere.it/JAST/preferences': 'infocamere_jast',
    'http://www.mulesoft.org/schema/mule/core': 'mulesoft_core',
    'http://www.mulesoft.org/schema/mule/documentation': 'mulesoft_documentation',
    'http://www.mulesoft.org/schema/mule/http': 'mulesoft_http',
    'http://www.mulesoft.org/schema/mule/secure-properties': 'mulesoft_secure_properties',
    'http://www.mulesoft.org/schema/mule/secure-property-placeholder': 'mulesoft_secure_property',
    'http://www.mulesoft.org/schema/mule/spring': 'mulesoft_spring',
    'http://org.wso2.securevault/configuration': 'wso2_config',
    'http://www.springframework.org/schema/aop': 'springframework_aop',
    'http://www.springframework.org/schema/beans': 'springframework_beans',
    'http://www.springframework.org/schema/context': 'springframework_context',
    'http://www.springframework.org/schema/jee': 'springframework_jee',
    'http://www.springframework.org/schema/tx': 'springframework_tx',
    'http://www.springframework.org/schema/util': 'springframework_util',
    'http://www.springframework.org/schema/p': 'springframework_p',
    'http://www.xmlsecurity.org/NS/#configuration': 'security_ns',
    'http://xml.avaya.com/endpointAPI': 'avaya_xml_api',
    'https://getpsalm.org/schema/config': 'getpsalm_config',
    'urn:jboss:portal:wsrp:producer:v2_6': 'jboss',
    'urn:mathworks.dispatcher.registry': 'mathworks_dispatcher',
    'urn:oasis:names:tc:xliff:document:1.2': 'oasis',
    'http://tempuri.org/ConfigurationFileSchema.xsd': 'tempuri_config',
}
DEFAULT_NAMESPACE_MAPPINGS = {prefix: namespace for namespace, prefix in NAMESPACE_MAPPINGS.items()}


def perform_xpath(element, xpath):
    """Perform an XPath selection on the given element.

    Args:
        element (lxml.Element): Element from the XML document to perform the XPath on.
        xpath (str): XPath expression.

    Returns:
        lxml.Element: Matched Element.

    """
    namespaces = {
        **DEFAULT_NAMESPACE_MAPPINGS,
        **{NAMESPACE_MAPPINGS[ns]: ns for ns in element.nsmap.values()},
    }

    matched_elements = element.xpath(
        xpath,
        namespaces=namespaces,
        regexp=False,
        smart_strings=False,
    )
    return matched_elements


def get_root(path):
    """Get root Element for the given xml file.

    Args:
        path (Path): Path to the xml file to get the root Element for.

    Returns:
        lxml.Element: Root element for the given xml file.

    Raises:
        InvalidSyntaxError: When file can not be parsed as XML.

    """
    parser = etree.XMLParser(ns_clean=True)
    try:
        root = etree.parse(path, parser).getroot()
    except etree.XMLSyntaxError:
        raise InvalidSyntaxError('Unable to parse xml file')
    return root
