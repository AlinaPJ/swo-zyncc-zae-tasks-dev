# %%
import textwrap

from taskrunner.task_utils.reporting import (
    ExcelReport,
    FormatName,
    ReportField,
    ReportGroup,
    flatten_report_groups,
)

from identification.reports.fmw_details import get_fmw_details_view

# %%
MIDDLEWARE_DETAILS_HEADERS = [
    ReportField('Machine'),
    ReportField('Domain Name', required=False),
    ReportField('IP Address', required=False),
    ReportField('Machine Name'),
    ReportField('UUID', required=False),
    ReportField('Operating System'),
    ReportField('Processor Type'),
    ReportField('VM Name', required=False),
    ReportField('Machine Type'),
    ReportField('Business Unit', required=False),
    ReportField('Environment Designation', required=False),
    ReportField('Machine Profile'),
    ReportGroup(
        'Licensable Product',
        ReportField('Publisher'),
        ReportField('Name'),
        ReportField('Included Product of', required=False),
        ReportField('Group'),
    ),
    ReportGroup(
        'Software Components',
        ReportField('Normalized Component'),
        ReportField('Component'),
        ReportField('Version', required=False),
        ReportField('Edition', required=False),
        ReportField('WebLogic Deployment Targets', required=False),
        ReportField('Instance', required=False),
    ),
    ReportGroup(
        'Related Application',
        ReportField('Publisher', required=False),
        ReportField('Name', required=False),
        ReportField('Version'),
    ),
    ReportField('Comments', required=False),
    ReportField('Internal Note', required=False),
    ReportGroup(
        'Source',
        ReportField('Evidence Type'),
        ReportField('Evidence File'),
        ReportField('File Path', required=False),
        ReportField('Evidence Set'),
    ),
]


# %%
def filter_view(view, header):
    allowed = {f.column_key for f in flatten_report_groups(header)}

    def filter_item(f):
        if isinstance(f, ReportGroup):
            kept = [child for child in f.fields if child.column_key in allowed]
            return ReportGroup(f.header, *kept) if kept else None
        return f if f.column_key in allowed else None

    def filter_rows(rows):
        return [
            {
                **row,
                'data': [out for f in row['data'] if (out := filter_item(f)) is not None],
                'children': filter_rows(row.get('children', [])),
            }
            for row in rows
        ]

    return {**view, 'data': filter_rows(view['data']), 'header': header}


# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_fmw_details.xlsx', 'fmw_details_report']

# %%
MIDDLEWARE_TITLE = 'Middleware Configuration - Customer Name'
TITLE = 'Notes & Actions'

COMMENTS = {
    'DISCLAIMER': {
        '': {
            'height': 310,
            'content': textwrap.dedent(
                """
                The information contained in this document represents the current view of SoftwareONE on the issues discussed as of the date of publication and is for information purposes only. Because SoftwareONE must respond to changing market conditions, it should not be interpreted to be a commitment on the part of SoftwareONE, and SoftwareONE cannot guarantee the accuracy of any information presented after the date of publication.

                SoftwareONE shall in no event be held responsible for any indirect, special, incidental, punitive, or consequential damages, however caused, or for any lost profits, loss of savings, loss of data or use, cost or procurement of substitute goods or services, whether in contract, tort or otherwise, arising out of, or in any way connected with the use of the information set forth in this document. Any potential direct liability is limited to the maximum amount of EUR 5,000.

                SOFTWAREONE MAKES NO WARRANTIES, EXPRESS, IMPLIED, OR STATUTORY, AS TO THE INFORMATION IN THIS DOCUMENT. It is the user’s sole responsibility to comply with all applicable copyright and other intellectual property right laws. No part of this document may be distributed, reproduced, stored in or introduced into a retrieval system, or transmitted into any form or by any means (electronic, mechanical, photocopying, recording, or otherwise), or for any purpose, without the express written permission of SoftwareONE. SoftwareONE may have patents, patent applications, trademarks, copyrights, or other intellectual property rights covering subject matter in this document. Except as expressly provided for in any written license agreement of SoftwareONE, the furnishing of this document does not give you any license to these patents, trademarks, copyrights, or other intellectual property.

                The information provided in this document is intended for the use of authorized customers of SoftwareONE only. If the information is used by a third party not being an authorized customer of SoftwareONE, SoftwareONE shall neither be held responsible for any direct nor for any indirect, special, incidental, punitive, or consequential damages, however caused, or for any lost profits, loss of savings, loss of data or use, cost or procurement of substitute goods or services, whether in contract, tort or otherwise.

                COPYRIGHT NOTICE. Copyright © 2025 SoftwareONE Group. All rights reserved. TRADEMARKS. SoftwareONE, the SoftwareONE logo, Zyncc, Lictionary and/or other SoftwareONE products referenced herein are either trademarks or pending trademarks of SoftwareONE AG. All other trademarks are the property of their respective owners.
                """,
            ),
        },
    },
    'Missing Data': {
        'Missing Contractual Documents': {
            'height': 140,
            'content': textwrap.dedent(
                """
                A number of original ordering documents (OD's), license agreements (LA's)  and/or support renewals (SR's) for the licenses as included in this engagement have not been provided. We assume these contractual documents are no longer available within your organization. It is however your responsibility - especially during the course of an audit - to proof the existence of your license entitlements. We highly recommend you to invest in setting up a proper license entitlement administration, to register, administer and track all the license entitlement documents (and its associated changes) in a complete and accurate manner. In case you would like to understand, how we could support you with this, please contact your account manager.

                An overview of what specific license entitlement documents are currently missing, can be found in the tab with reference "Entitlements Questions&Remarks". The license entitlements as included in the scope of this engagement are based upon the completeness and accuracy of the entitlement information as provided by you and as reflected in the "Purchase Details" and "Entitlements Summary" overview of this report. In theory it is possible that other license entitlement documents are still available. Any new license entitlement documents that may come available will have an impact on the above listed license compliance overview.
                """,
            ),
        },
        'Missing CPU Output Logfiles': {
            'height': 85,
            'content': textwrap.dedent(
                """
                During our technical analysis, a number of virtual/physical servers have been identified for which no CPU output log files have been provided. These CPU output log-files are required for the analysis, since these details specify the required number of licenses deployed on these servers. At the date of the report, these servers are assumed with a hardware configuration of 2 sockets with 8 cores per processor. These CPU output log files are missing for the servers as listed in the below table:

                Action: Please run the CPU queries on the servers listed below. In case the Oracle program is running on a virtualization technology, also run the CPU queries on the physical server layer hosting the virtual machines.
                """,
            ),
        },
        'Missing VMware Infrastructure': {
            'height': 75,
            'content': textwrap.dedent(
                """
                As a result of the technical analysis performed, it has become clear that some software programs are deployed on VMware . At the date of this report, the requested VMware infrastructure details have NOT been provided. If and when the VMware Infrastructure details are provided, the actual conclusions can change.

                Action: Please run the PowerCLI script on the vCenter where the machines below are hosted.
                """,
            ),
        },
        'Missing Data - ESX host managed by vCenter': {
            'height': 75,
            'content': textwrap.dedent(
                """
                As a result of the technical analysis performed, we have identified a number of ESXi hosts that are managed by the vCenter. The hardware specifications provided are however not sufficient to complete the analysis. This since all the physical cores of all the ESXi hosts that are managed by the vCenter are required to be licensed.

                Action: Please run the PowerCLI script on the ESXi host that is hosting the virtual machine with the name: <<XXXX>>
                """,
            ),
        },
    },
    'Virtualization': {
        'Oracle on VMware - vSphere versions': {
            'height': 280,
            'content': textwrap.dedent(
                """
                Oracle classifies VMware virtualization technology as a so called "Soft Partitioning" technology as per its Server Partitioning policy (https://www.oracle.com/a/ocom/docs/it-infrastructure/partitioning-070609.pdf). As per this policy, VMware is not recognized as a technology to limit the amount of physical cores of the ESX hots that are required to licensed.

                To be more specific:

                In VMware 's vSphere  - up to version. 5.0 - a shared storage is required for an end-user to move the virtual machines running Oracle throughout the VMware environment. In these situations, the Oracle software is installed on shared storage and the entire cluster(s) connected to the shared storage, have the ability to run Oracle. Oracle requires you to license all the physical cores of the physical ESXi hosts that are part of the cluster that is connected to shared storage within the VMware environment.


                In VMware 's vSphere  -  from version 5.1 till version 6.0 -  end-users no longer need to have a shared storage to live migrate a running virtual machine. The end-user can move the virtual machine running Oracle anywhere within the vCenter Server Instance. The shared storage no longer serves as the install point to run the Oracle programs because of the ability to move a virtual machine from one host to another within the vCenter Server Instance using vMotion. Oracle requires you to license all the physical cores of all the physical ESXi hosts that are part of one and the same vCenter Server Instance, including across datacenters within the vCenter Server Instance, since the end-user has the ability to move the virtual machine running Oracle software to any server within the vCenter Server Instance.


                In VMware 's vSphere - from version 6.0 or higher - a running virtual machine can move across vCenter Server Instances which impacts licensing across the entire environment. Oracle requires you to license all the physical cores of all the physical ESXi hosts of all the vCenter Server Instance(s) which have hosts with ESXi 5.1 or later hypervisors.
                """,
            ),
        },
        'Oracle on VMware - Standalone ESXi host': {
            'height': 75,
            'content': textwrap.dedent(
                """
                Please note that you have virtual machines with Oracle programs installed upon it, which are hosted on a standalone ESXi host, not managed by a vCenter. A standalone ESXi host can support multiple virtual machines and multiple resource pools, but contains a single default datacenter and a single root folder. The virtual machine can not be "running" on any other ESX host. Because of this, only the hardware specifications of this standalone ESXi host are required to be taken into account from a licensing perspective (and not from all the ESXi hosts being part of the different vCenter Server Instances).
                """,
            ),
        },
        'Oracle on VMware - SAN Segregation Approval': {
            'height': 235,
            'content': textwrap.dedent(
                """
                In VMware 's vSphere - from version 6.0 or higher - a running virtual machine can move across vCenter Server Instances which impacts licensing across the entire environment. As a standard practice, Oracle requires you to license all the physical cores of all the physical ESXi hosts of all the vCenter Server Instance(s) which have hosts with ESXi 5.1 or later hypervisors.  This typically results in a situation that you are required to have a large amount of cores that would need to be licensed.

                As an exception, Oracle is willing to allow you to count the required number of licenses in a different manner, but that requires you to isolate your storage and your network for you deployment and usage of the Oracle software on VMware . In preparation of Oracle's approval - to provide non-standard language as an amendment on your license agreement to "ring-fence" the VMware environments on which Oracle programs are deployed ( and to only license these isolated ring-fenced environments) - the following details need to be provided to Oracle:

                Infrastructure Diagram: An architectural diagram of the environment showing the isolation in place on network and storage level.
                Description how storage will be isolated for Oracle usage (e.g. SAN storage environment is using LUN zoning/masking technologies to assign and isolate LUNS to specific physical hosts and therefore to specific ESX clusters)
                Description how network isolation will be achieved for Oracle usage (e.d. dedicated non-routable Oracle VLAN(s) are setup on the network level. The VLAN is created on the Enclosures, Enclosure Uplinks and ESXi blades. A Vmotion VMKernel port is created on the ESXi host in the Oracle clusters using the Oracle VLAN. By doing this on both the physical and virtual infrastructure you make sure it is not possible to do a vMotion outside of the dedicated Oracle VLAN and thus Oracle Clusters)
                How Oracle will be able to verify this configuration. (e.g. Oracle is able to verify this configuration during the course of an audit by asking print screens of the vCenter, Storage and Network consoles)
                """,
            ),
        },
    },
    'Oracle Fusion Middleware - Notes & Identified Risks': {
        # Notes for WebLogic Server
        'Oracle Middleware - WebLogic Server Standard Edition': {
            'height': 75,
            'content': textwrap.dedent(
                """
                Oracle WebLogic Server Standard Edition licenses include the right to make use of the following products/components: Core WebLogic application server, with Administration Console, Configuration Wizard, Upgrade Framework Oracle Toplink, Oracle Application Development Framework, Oracle MapViewer, Oracle JDeveloper, Oracle Enterprise Pack for Eclipse, Kodo Enterprise, Oracle Security Developer Tools, Oracle Web Tier and Oracle Enterprise Manager Fusion Middleware Control.
                In case only these products/components are found to be deployed, WebLogic Server Standard Edition licenses are allocated.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Enterprise Edition': {
            'height': 65,
            'content': textwrap.dedent(
                """
                Oracle WebLogic Server Enterprise Edition licenses include the right to make use of the products/components that are part of the Oracle WebLogic Server Standard Edition licenses but enables you as an end-user to create WebLogic clusters as well.
                In case clustering support is required - and identified during the technical analysis - then WebLogic Server Enterprise Edition licenses are allocated.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Suite': {
            'height': 100,
            'content': textwrap.dedent(
                """
                Oracle WebLogic Suite licenses include the right to make use of the products/components that are part of the WebLogic Server Enterprise Edition licenses but entitles you as well to make use of Oracle Coherence Enterprise Edition, Oracle Internet Application Server Enterprise Edition, Oracle Verrazzano Enterprise Edition, Java SE Suite.
                Oracle Internet Application Server Enterprise Edition includes on its turn the right to make use of Oracle Internet Directory, Oracle Single Sign-On, Oracle Discoverer, Oracle Reports Services, Oracle Forms Services, Oracle WebLogic Server, Oracle Containers for Java EE, Oracle Portal, Oracle Web Cache and Oracle Directory Integration Platform.
                In case either Oracle Coherence and WebLogic Server or Oracle Internet Application Server and WebLogic Server are found to be deployed on a server, then Oracle WebLogic Suite licenses are allocated.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Standard Edition Licensed with WebLogic Server Enterprise Edition': {
            'height': 50,
            'content': textwrap.dedent(
                """
                The right to make use of Oracle WebLogic Standard Edition is included in the license for Oracle WebLogic Enterprise Edition. Your surplus licenses available for WebLogic Enterprise Edition have been used to (partially) cover the deployment of Oracle WebLogic Standard Edition.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Standard Edition on VMware': {
            'height': 90,
            'content': textwrap.dedent(
                """
                Oracle WebLogic Server Standard Edition licenses can only be deployed on servers with a maximum capacity of 4 sockets. In case you deploy Oracle WebLogic Server Standard Edition on a VMware environment - and such VMware environment is making use of vSphere version 6.0 and higher - then all the physical servers of all the vCenter Server Instances running vSphere version 6.0 or higher and an ESXi version 5.1 or higher are required to meet this deployment restriction.
                In other words, all the ESX hosts that are part of your VMware environment may not exceed the total capacity of 4 sockets. In case these conditions are not met, Oracle will require you to license for the Oracle WebLogic Server Enterprise Edition. In this scenario we do recommend you to obtain a " SAN Segregation Approval" from Oracle, to avoid such situation.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Basic part of Internet Application Server': {
            'height': 65,
            'content': textwrap.dedent(
                """
                Oracle WebLogic Server Basic is an included program of the license Oracle Internet Application Server Enterprise Edition and no additional license is calculated for these deployments if and when both Oracle WebLogic Server Basic and Oracle Internet Application Server Enterprise Edition have been found deployed.
                Only licenses for Internet Application Server Enterprise Edition have been accounted for.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Missing Configuration': {
            'height': 110,
            'content': textwrap.dedent(
                """
                On a number of servers, WebLogic Server Standard Edition licenses are allocated. However, the configuration files (config.xml) that provide further information about the WebLogic Domain configuration, including clustering evidence, were not available within the output.
                WebLogic Server Standard Edition does not allow you to use the clustering feature. Therefore, if WebLogic clusters are configured, you would be required to license WebLogic Server Enterprise Edition instead.

                Action: You are requested to validate if WebLogic Server clustering is used on the servers where WebLogic Server Standard Edition and Weblogic Server Restricted Use Standard Edition are allocated.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server Unspecified (OUI & BEA)': {
            'height': 110,
            'content': textwrap.dedent(
                """
                On a number of servers, the WebLogic Server Unspecified (OUI & BEA) component has been found.

                FNMS picks up evidences from the Oracle Universal Installer (OUI) and BEA files, but these are Installer Evidences which could potentially be false positives. On machines where this component is found, these installer evidences have reported WebLogic Server but no FMW scan has been performed on the server by Flexera.

                Action: You are requested to verify if these are actual WebLogic Server installations, as this may potentially affect your compliance.
                """,
            ),
        },
        'Oracle Middleware - Unknown OPMN Instance': {
            'height': 110,
            'content': textwrap.dedent(
                """
                On a number of servers, the Oracle Process Manager and Notification (OPMN) instance IAS-1 / instance1 have been found.

                OPMN Instances are normally a part of an Internet Application Server / Web Tier configuration and as such would require a license to cover them. From the provided outputs, however, it is not clear what this OPMN instance is being used for, and as such, it has been assumed that <LICENSE> would be suitable to cover the potential usage.

                Action: You are requested to verify what this/these OPMN instance(s) are being used for, as this may change your compliance.
                """,
            ),
        },
        'Oracle Middleware - Access Manager Basic with Internet Application Server': {
            'height': 360,
            'content': textwrap.dedent(
                """
                The software component "Oracle Access Manager" is found to be installed on a number of servers. Oracle Access Manager is found to be installed in conjunction with Internet Application Server components. Oracle Access Manager can either be licensed as a stand-alone program, or as part of Internet Application Server license - only if the Access Manager Basic features are used.

                Licensing Access Manager Basic with Internet Application Server:

                Access Manager Basic is a version of Oracle Access Manager that is available in licenses for the following Oracle products: Oracle Internet Application Server Standard Edition, Oracle Internet Application Server Standard Edition One, Oracle Internet Application Server Enterprise Edition, Oracle Forms and Reports. The license for each edition of Oracle Internet Application Server enables the right to use of the Oracle Access Manager Basic license. Oracle Access Manager Basic is only for providing single sign-on capabilities to Oracle Internet Application Server and for custom Java applications previously developed for Oracle Containers for Java EE (OC4J). Oracle Access Manager Basic license rights are also granted to Oracle Forms and Reports running on WebLogic Server.

                The Oracle Access Manager Basic license includes Oracle Access Manager usage rights, with the limitations summarized below:
                    • No explicit usage of Access Manager SDK
                    • No explicit usage of Custom Plug-Ins
                    • LDAP limited to Oracle Internet Directory/Oracle Unified Directory
                    • Application Server limited to Oracle Containers for Java EE (OC4J) or WebLogic Server
                    • Web Server limited to Oracle HTTP Server (OHS)
                    • No integration with Oracle Adaptive Access Manager permitted
                    • No integration with Oracle Identity Federation permitted

                It was assumed that Access Manager is used for single sign on.

                Action: You are requested to confirm if the components are only installed for the purpose of single sign on, and abide by the limitations established by Oracle. If the components are in use, you are requested to specify for what specific purpose these components are in use. If these components are only installed, it is recommended to remove the components from your servers, since Oracle requires you to license the software once it is "installed and/or running".
                """,
            ),
        },
        # Notes for Coherence
        'Oracle Middleware - WebLogic Server & Coherence': {
            'height': 155,
            'content': textwrap.dedent(
                """
                Oracle Coherence has been found to be installed on a number of servers in conjunction with Oracle WebLogic Server. Oracle Coherence can be installed and licensed as a stand-alone product or installed and used in combination with WebLogic Server. Oracle's WebLogic Suite licenses do include the right to install and make use of Oracle Coherence.

                As of version 12.1.2 and higher, the download and installation of Oracle Coherence is done together with WebLogic Server and as such, you cannot avoid installing Oracle Coherence. Oracle does not require you to license the installed Oracle Coherence programs in that case, unless you are making use of the in-memory clustering cache data grid in production.

                Any installation of Oracle Coherence prior to 12.1.2 may be required to be licensed, since you as an end-user do have the option to NOT install Oracle Coherence during the universal installer as provided by Oracle.

                Action: You are requested to confirm if Coherence is actually being used, and if it is not, it is recommended that this component be uninstalled.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server and Coherence Clusters': {
            'height': 145,
            'content': textwrap.dedent(
                """
                Oracle Coherence is installed on the <server name> server in conjunction with Oracle WebLogic Server. Oracle Coherence can be installed and licensed as a stand-alone product or installed and used in combination with WebLogic Server. Oracle's WebLogic Suite licenses do include the right to install and make use of Oracle Coherence.

                As of version 12.1.2 and higher, the download and installation of Oracle Coherence is done together with WebLogic Server and as such, you cannot avoid to install Oracle Coherence. In such a scenario, Oracle does not require you to license the installed Oracle Coherence programs, unless you are making use of the in-memory clustering cache data grid in production.
                Coherence clusters have been detected on a number of servers, as such the Coherence usage has been account for.

                Any installation of Oracle Coherence prior to 12.1.2 may be required to be licensed, since you as an end-user do have the option to NOT install Oracle Coherence during the universal installer as provided by Oracle.
                """,
            ),
        },
        # Notes for Forms and Reports
        'Oracle Middleware - Forms and Reports and WebLogic Server Basic': {
            'height': 140,
            'content': textwrap.dedent(
                """
                Forms and Reports licenses include the right to make use of WebLogic Server Basic, restricted to running OFR applications only. WebLogic Server Basic comes with a series of restrictions that must be technically enforced and maintained by the customer. We cannot determine from the collected data if these restrictions are respected or not. If the restrictions are breached, you will be required to purchase WebLogic Standard Edition licenses or higher, depending on the breach.

                The list of WebLogic Server functionalities that would trigger full-use licensing can be checked through the following link: https://docs.oracle.com/en/middleware/fusion-middleware/fmwlc/weblogic-server-basic.html#GUID-EF606616-597A-4CF4-A2AA-25D91E32FB4B

                Action: You are requested to validate that the WebLogic Server Basic license restrictions are met. Alternatively, we can provide you with a script that checks the usage of the WebLogic Basic features - which follows the methodology that Oracle would apply during audits.
                """,
            ),
        },
        'Oracle Middleware - Forms and Reports with Web Services Manager': {
            'height': 90,
            'content': textwrap.dedent(
                """
                Web Services Manager components are found to be installed on several machines - evidence detected in the Oracle Universal Installer file - comps.xml.
                A license to OFR includes a restricted-use license to Oracle Web Services Manager. Use of Oracle Web Services Manager is restricted to use with the Forms Application Deployment Services (FADS) only.

                Action: You are requested to validate if Web Services Manager is used solely for the above purpose or not.
                """,
            ),
        },
        'Oracle Middleware - Weak Evidences from comps.xml': {
            'height': 55,
            'content': textwrap.dedent(
                """
                A number of <<Product Name>> components are found to be installed on several machines - evidence detected in the Oracle Universal Installer file - comps.xml.

                Action: You are requested to validate if these component are installed by default, as a dependency for the Forms and Reports setup, or if they were intentionally installed for other purposes.
                """,
            ),
        },
        # Notes for License Restrictions
        'Oracle Middleware - Restricted Use Licenses': {
            'height': 180,
            'content': textwrap.dedent(
                """
                A number of licensable software components have been included as restricted-use license with other licenses. The below listed license allocation was based on the assumption that these components are used restrictively, with the purpose of supporting the use of the products towards which they were allocated. If this would not be the case, these licensable components are required to be licensed separately.
                More information about the restricted usage of these components, can be found in the Fusion Middleware Licensing User Manual:  https://docs.oracle.com/en/middleware/fusion-middleware/12.2.1.4/fmwlc/licensing-information.pdf.
                Licensable Component - Allocated License

                    Entitlements Server Basic - SOA Suite
                    Access Manager (Basic)  - WebLogic Server Suite

                Action: You are requested to confirm that these components are indeed used solely for the purpose of supporting the functionality of the associated programs.

                For details regarding the servers where these components are deployed, please check the "Middleware Configuration" tab.
                """,
            ),
        },
        'Oracle Middleware - Products with Limited Use Rights Validation': {
            'height': 155,
            'content': textwrap.dedent(
                """
                Part of your Oracle products are governed by Limited Use terms and conditions. As per our understanding, you have the right to use the programs below for <<specify the limited use rights>>.

                <<WebLogic Suite - 60 Named User Plus>>
                <<WebLogic Suite - 14 Processor>>
                <<SOA Suite for Oracle Middleware - 20 Named User Plus>>

                It is however not specified, as per our records, <<what application is in the scope of this limitation/if this limitation is being respected>>, and this might have an impact on how the licenses are allocated.

                Action: You are requested to confirm if the mentioned limitation are being respected.
                """,
            ),
        },
        'Oracle Middleware - Embedded Software Use Rights per Business Unit': {
            'height': 100,
            'content': textwrap.dedent(
                """
                Your Oracle products are governed by the Embedded Software License Distribution terms and conditions. As per our understanding, you have the right to use the purchased programs for the purpose of the following applications only: <<APP1 - BU1>>, <<APP2 - BU2>>.

                A number of custom application evidences have been detected on your servers, but an exact split among the <<three applications and/or Business Unit>> cannot be performed.

                Action: Your input is required to provide a mapping of the reported servers towards the associated entity and custom applications deployed on the respective servers. <<Please use the "Entity and Custom Apps" tab to provide this information>>.
                """,
            ),
        },
        # Notes for SOA SUITE
        'Oracle Middleware - FMW Adapters': {
            'height': 100,
            'content': textwrap.dedent(
                """
                The following Oracle Fusion Middleware Adapters have been found to be deployed within the WebLogic Server configuration files:  Oracle E-Business Suite Adapter, Integration Adapter for JDE World, Application Adapter for Siebel, Application Adapter for SAP.

                These adapters are generally included as part of the default installation of SOA Suite/Service Bus. As such, they are only licensable if you are indeed making use of any of them.

                Action: You are requested to confirm if any the found adapters are actually used.
                """,
            ),
        },
        'Oracle Middleware - SOA Suite Components on OBIEE Domains': {
            'height': 155,
            'content': textwrap.dedent(
                """
                The components Enterprise Scheduler ("ESSAPP") and Web Services Manager - Policy Manager ("wsm-pm") are found to be installed on your server(s), deployed on OBIEE domains. These two components are normally part of the SOA Suite for Oracle Middleware license.

                Action: You are requested to confirm if the "ESSAPP" and "WSM-PM" components are actually in use and (if so) for what purposes.

                If these components are possibly only unintentionally installed or also actually used, it would be recommended to uninstall them, if your configuration allows it.

                For additional details, please check the "Middleware Configuration" tab, by filtering for the comments below on the "Comment" column:

                "This is a SOA Suite component and thus would normally require a SOA Suite license. However, you are requested to validate if this component is configured and used solely as a dependency for the OBIEE products on this machine."
                """,
            ),
        },
        'Oracle Middleware - SOA Suite Pre-requisites': {
            'height': 110,
            'content': textwrap.dedent(
                """
                The deployment of Oracle's SOA Suite for Oracle Middleware requires a license for WebLogic Suite as a pre-requisite. Since components of SOA Suite for Oracle Middleware are found, these servers are as well accounted for with a WebLogic Suite license.
                If the component(s) is/are only installed and not used (and such component(s) can be deinstalled), these servers could be licensed with WebLogic Server Enterprise Edition.
                This since WebLogic Server clustering is used, which requires a WebLogic Server Enterprise Edition license; Oracle WebLogic Server Standard Edition or Basic Edition licenses do not allow the use of WebLogic Server clustering.

                For additional details, please check the "Middleware Configuration" tab, by filtering "WebLogic Suite" on the "Licensable Product - Name" column.
                """,
            ),
        },
        'Oracle Middleware - SOA Suite for Oracle Middleware and Service Bus': {
            'height': 75,
            'content': textwrap.dedent(
                """
                As a result of the technical analysis performed, Service Bus has been found installed on a number of servers where SOA Suite for Oracle Middleware is installed as well. Service Bus can be installed and licensed as a stand-alone product or installed and used in combination with SOA Suite for Oracle Middleware.
                Oracle SOA Suite for Oracle Middleware licenses do include the right to install and make use of Service Bus.
                Please see the deployment details overview to understand on which specific servers this program has been found to be deployed.
                """,
            ),
        },
        'Oracle Middleware - SOA Suite and BPEL PM Option with Internet Application Server': {
            'height': 85,
            'content': textwrap.dedent(
                """
                Normally, SOA Suite and BPEL PM Option require WebLogic Suite as a prerequisite license. However, customers who have previously licensed BPEL Process Manager Option and SOA Suite for Oracle Middleware on Oracle Internet Application Server Enterprise Edition have the right to use WebLogic Server Basic to run those products on WebLogic Server as part of their existing Oracle Internet Application Server Enterprise Edition license.
                This right is only for products that previously ran on Oracle Internet Application Server and does not include the right to run Oracle Service Bus or Oracle Complex Event Processing (CEP) on WebLogic Server Basic.
                """,
            ),
        },
        'Oracle Middleware - SOA Suite Components on OBIEE and ADF Domains': {
            'height': 250,
            'content': textwrap.dedent(
                """
                The components Enterprise Scheduler ("ESSAPP") and Web Services Manager - Policy Manager ("wsm-pm") are found to be installed on your server(s), deployed on OBIEE and ADF clusters/ domains. These two components are part of the SOA Suite for Oracle Middleware license and as such, this license is allocated to the servers on which these software components are found to be installed in conjunction with OBIEE and/ or ADF.

                Action: You are requested to confirm if the "ESSAPP" and "WSM-PM" components are actually in use and (if so) for what purposes. This to validate if these components are possibly only unintentionally installed or if they are configured as mandatory dependencies for the OBIEE and Application Development Framework products. If these components are not used, it would be recommended to de-install them, if your configuration allows it.

                For additional details, please check the "Middleware Configuration" tab, by filtering for the comments below on the "Comment" column:

                "Web Services Manager is a SOA Suite component and thus would normally require a SOA Suite license. However, you are requested to validate if this component is configured and used solely as a dependency for the OBIEE products on this machine."

                "Enterprise Scheduler is a SOA Suite component and thus would normally require a SOA Suite license. However, you are requested to validate if this component is configured and used solely as a dependency for the OBIEE products on this machine."

                "Web Services Manager is used with both ADF and OBIEE on this server. Thus a SOA Suite license was allocated."
                """,
            ),
        },
        'Oracle Middleware - Business Process Management with SOA Suite': {
            'height': 165,
            'content': textwrap.dedent(
                """
                A number of Business Process Management components were identified as being deployed on several servers. The identified components are:
                - business process management process roles
                - business process management workspace
                - business process management bac server

                Business Process Management components can be installed either as part of the required SOA Suite infrastructure, or independently - for the purpose of using the Unified Business Process Management Suite. It was considered that the BPM components were installed as part of the default SOA Suite installation and as such they do not require a separate license.

                Action: Please confirm if indeed the Business Process Management components have been installed and used as part of the SOA Suite domain installation only. If not, Unified Business Process Management Suite licenses would be required.
                """,
            ),
        },
        # Notes for Business Intelligence Technology
        'Oracle Middleware - Business Intelligence Mobile App Designer': {
            'height': 120,
            'content': textwrap.dedent(
                """
                The software component "Business Intelligence Mobile App Designer ("bimad")" is configured to run on one ore more servers. This component was initially licensed under BI Mobile, which is no longer sold as a standalone product, but as part of Mobile Suite or Business Intelligence Suite Foundation Edition.

                Action: You are requested to confirm if this component is used and for what purposes, in order to validate if any additional licenses are required.

                If the component is only installed and not used, it would be recommended to remove it, if the (configuration) setup allows it.

                For additional details, please check the "Middleware Configuration" tab.
                """,
            ),
        },
        'Oracle Middleware - Analytics Publisher and Internet Application Server': {
            'height': 65,
            'content': textwrap.dedent(
                """
                Please note that a license to Internet Application Server Enterprise Edition includes a restricted-use license to Analytics Publisher (former BI Publisher).
                Use of Oracle Analytics Publisher is restricted to use for production deployment purposes only. For use of Oracle Analytics Publisher with application development and testing, a full use Oracle Analytics Publisher, Oracle Business Intelligence EE, or Internet Developer Suite license is required.
                """,
            ),
        },
        'Oracle Middleware - Essbase Plus': {
            'height': 90,
            'content': textwrap.dedent(
                """
                Essbase components are found to be deployed on one or more of your server(s). Oracle Essbase can be licensed either as a standalone product, or as an included product of Oracle Business Intelligence Suite Foundation Edition (with full use rights) or Hyperion Planning (with restricted-use rights).
                Nevertheless, since your current license entitlements and associated technical entitlements do not specify that you are entitled to deploy Oracle Essbase, you would be required to obtain Essbase Plus licenses to cover your actual deployments.
                For additional details, please check the "Middleware Configuration" tab, by filtering "Essbase Plus" on the "Licensable Product - Name" column.
                """,
            ),
        },
        'Oracle Middleware - Essbase EDSDomain': {
            'height': 60,
            'content': textwrap.dedent(
                """
                On a number of servers, the WebLogic EDSDomain is configured. The EDSDomain (Essbase Deployment Server) suggests the presence of Essbase Plus, therefore Essbase Plus licenses have been allocated.
                Action: You are requested to confirm if indeed Essbase is installed. If not, please clarify what is the purpose of the EDSDomain in WebLogic Server.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server and Business Intelligence Foundation Suite': {
            'height': 115,
            'content': textwrap.dedent(
                """
                On the BI machines, it was assumed that WebLogic Server is used restrictively and was included under the Business Intelligence Foundation Suite license:

                "WebLogic Server Standard Edition (restricted to use for Analytics / OBI components within Oracle Analytics Server only). Note: If clustering is desired, customer must purchase or supply WebLogic Server Enterprise Edition (or alternative JEE server when certified for OBI 11g)."

                In the current setup you do deploy the bi_cluster, but it was assumed that this is part of the default OBIEE configuration.

                Action: You are requested to validate if this is correct. Otherwise, WebLogic Server Enterprise Edition licenses would be required.
                """,
            ),
        },
        'Oracle Middleware - Business Intelligence Suite Foundation Edition Measured by NUP': {
            'height': 180,
            'content': textwrap.dedent(
                """
                Oracle Business Intelligence Suite Foundation Edition includes the right to make use of Analytics Server (former Business Intelligence Suite Extended Edition) and Essbase Plus. Analytics Server includes the right to make use of Analytics Publisher and the right to use WebLogic Server Standard Edition (restricted to use for OBI components within Analytics Server only).

                The deployments of Analytics Publisher, Essbase and WebLogic Server Standard Edition on servers being used for Oracle Business Intelligence can as such be licensed with the available Oracle Business Intelligence Foundation Suite licenses. A minimum of 20 Named User Plus licenses is applicable.
                The number of required Named User Plus licenses is determined by looking at the highest of:
                a) the minimum required number of Named User Plus licenses or
                b) the actual number of distinct individuals authorized to make use of the Oracle Business Intelligence Suite Foundation Edition licenses.

                Action: In order to determine this actual number of users, please provide a list of the distinct individuals (first name, last name) which are either directly or indirectly authorized to make use of the Business Intelligence Suite Foundation Edition licenses.
                """,
            ),
        },
        'Oracle Middleware - Analytics Server Missing Entitlements': {
            'height': 155,
            'content': textwrap.dedent(
                """
                Please note that a number of business intelligence components - for which we do not have entitlements records - have been found to be installed on a number of servers. Therefore, Oracle Analytics Server licenses have been allocated to cover the respective usage.

                Additionally the BI Mobile App Designer component was detected in the BI configuration. BI Mobile App Designer was initially licensed under BI Mobile, which is no longer sold as a standalone product, but as part of Mobile Suite or Business Intelligence Suite Foundation Edition. However, we first want to confirm why this component is installed and if it being used or not.

                Action: Please confirm if you own additional middleware licenses that have not been provided and which could cover the deployment for the above mentioned programs.

                For more details regarding the installed components, please refer to the "Middleware Configuration" and filter by the name "Analytics Server" on the "Licensable Product - Name" column.
                """,
            ),
        },
        'Oracle Middleware - Informatica PowerCenter and PowerConnect Adapters Use Rights': {
            'height': 195,
            'content': textwrap.dedent(
                """
                Informatica PowerCenter components were detected on several servers.

                “Informatica PowerCenter and PowerConnect Adapters may not be used on a standalone basis or as a standalone ETL tool. The Informatica Power Center and PowerConnect Adapters may be used with any data source provided the target(s) are: (i) the Oracle Business Intelligence applications programs (excluding Hyperion Enterprise Performance Management Applications), (ii) the underlying platforms on which the Oracle Business Intelligence Suite Foundation Edition program, Oracle Analytics Server program, Oracle Analytics Server Standard Edition One or associated components run, or (iii) a staging database for any of the foregoing. Informatica Power Center and PowerConnect Adapters may also be used where the Oracle Business Intelligence applications (excluding Hyperion Enterprise Performance Management Applications) programs are the source and non-Oracle Business Intelligence application programs are the target, provided, that users do not use Informatica PowerCenter and PowerConnect Adapters to transform the data. When licensing by the Named User Plus metric, the user count must be tied to the target Oracle Business Intelligence application user count and the minimum is 20.

                It was assumed that Informatica PowerCenter and PowerConnect Adapters is used for the purpose of deploying the Oracle Business Intelligence Applications.

                Action: If this is not the case, you are requested to validate what is the use of the found Informatica components and if they are governed by a different license agreement between you and Informatica directly.
                """,
            ),
        },
        'Oracle Middleware - Informatica PowerCenter and PowerConnect Adapters - Processor Metric': {
            'height': 125,
            'content': textwrap.dedent(
                """
                Oracle Informatica PowerCenter and PowerConnect Adapters components and running processes have been identified on a number of middleware servers. As per the Processor metric definition:

                "For the purposes of the following programs: Informatica PowerCenter and PowerConnect Adapters, and Application Adapter for Warehouse Builder for: PeopleSoft, Oracle E-Business Suite, Siebel, and SAP, only the processor(s) on which the target database is running must be counted for the purpose of determining the number of licenses required."

                Action: You are requested to validate and confirm back the names of the target databases, in order to determine the license compliance for this program.
                In case that these database servers are not part of the scope for the current Software Compliance Review, additional hardware details will be required from your side.
                """,
            ),
        },
        'Oracle Middleware - Real-Time Decision Server and Entitlements Server': {
            'height': 75,
            'content': textwrap.dedent(
                """
                The software components "Real-Time Decision Server" and "Entitlements Server" are found to be installed on a number of servers. Real-Time Decision Server includes the right to make use of Entitlements Server Basic. Based on this, it was assumed that this restricted-use right is applicable for your case.
                Action: You are requested to confirm if Entitlements Server Basic is used with the Real-Time Decision Server only. If these components are only installed, it is recommended to remove the components from your servers, since Oracle requires you to license the software once it is "installed and/or running".
                """,
            ),
        },
        # Notes for Tuxedo
        'Oracle Middleware - Tuxedo Jolt': {
            'height': 100,
            'content': textwrap.dedent(
                """
                Oracle Tuxedo Jolt is an add-on product which extends the Tuxedo functionalities. Oracle Tuxedo Jolt consists of two components: Oracle Tuxedo Jolt server and Oracle Tuxedo Jolt client. Oracle Tuxedo Jolt must be separately licensed for each computer where the Oracle Tuxedo Jolt server component is installed. A license to Oracle Tuxedo Jolt includes the Tuxedo Jolt client software.

                Note that the Jolt components installed with the Tuxedo installer have been ignored, since they are not Jolt Server components. Only the machines where the Jolt Server is running have been licensed for Oracle Tuxedo Jolt.
                """,
            ),
        },
        # Notes for IDM Products
        'Oracle Middleware - Identity Manager Connectors': {
            'height': 65,
            'content': textwrap.dedent(
                """
                Action: You are requested to confirm if any of the Identity Manager Connectors are installed/ in use.
                If so, please provide the number of Connectors, where a Connector "is defined as each connector connecting the software product with an external product. A unique connector is required for each distinct product with which the software product is required to interface".
                """,
            ),
        },
        'Oracle Middleware - Identity Manager Connector for PeopleSoft Enterprise Applications': {
            'height': 95,
            'content': textwrap.dedent(
                """
                Peoplesoft Identity Manager Listener files have been scanned by the script on a number of servers: "peoplesoftoimlistener.ear"/"peoplesoftoimlistener.war". These files would indicate a potential installation of the Identity Manager Connector for Peoplesoft, which is required to be licensed separately. Furthermore, a prerequisite license for either Oracle Identity Manager, Oracle Identity Governance Suite, Oracle Enterprise Identity Services Suite, or Oracle Identity and Access Management Suite Plus is mandatory to license and use an Oracle Identity Manager Connector.

                Action: You are requested to specify what is the purpose of these detected files and if indeed you are making use of Identity Manager and associated connectors.
                """,
            ),
        },
        'Oracle Middleware - Identity and Access Management Suite Plus - Employee User': {
            'height': 75,
            'content': textwrap.dedent(
                """
                Identity and Access Management Suite Plus is licensed on Employee Users. An Employee User is defined as "an individual authorized by you to use the application programs which are installed on a single server or multiple servers, regardless of whether or not the individual is actively using the programs at any given time".

                Action: You are required to confirm the total number of Employee Users who are authorized to access the IDM programs.
                """,
            ),
        },
        'Oracle Middleware - Access Management Suite Plus Missing Entitlements': {
            'height': 100,
            'content': textwrap.dedent(
                """
                On a number of servers, several components are detected, which were bundled with Access Management Suite Plus (AMSP) licenses: Access Manager, Entitlements Server, Mobile Security Suite.

                Action: You are requested to validate if such licenses are available, or equivalent licenses which could cover the usage for the detected configuration.

                Depending on your feedback, this might also change the compliance for WebLogic Server, as for these servers, its usage was considered to be covered by the AMSP licenses.
                """,
            ),
        },
        'Oracle Middleware - Access Manager - Non-Employee User External': {
            'height': 80,
            'content': textwrap.dedent(
                """
                Access Manager is found to be deployed on several servers. You own <<N>> Non-Employee User - External Access Manager licenses with expired technical support.
                Non Employee User - External: is defined as an individual, who is not your employee, contractor or outsourcer, authorized by you to use the application programs which are installed on a single server or multiple servers, regardless of whether or not the individual is actively using the programs at any given time.

                Action: You are requested to confirm the number of Non-Employee Users - External.
                """,
            ),
        },
        'Oracle Middleware - Access Manager with WebCenter Portal and WebLogic Suite': {
            'height': 315,
            'content': textwrap.dedent(
                """
                The software component "Oracle Access Manager" is found to be installed on a number of servers. Oracle Access Manager is found to be installed in conjunction with WebCenter Portal and WebLogic Server components. Oracle Access Manager can either be licensed as a stand-alone program, or as part of WebCenter Portal or as part of WebLogic Suite license - only if the Access Manager Basic features are used.

                Licensing Access Manager with WebCenter Portal:

                only for the purpose of enabling Single-Sign On (SSO) between WebCenter Portal components. Use of Oracle Access Manager to a) enable SSO for any custom services or functions or third party applications; b) Direct Oracle Access Manager SDK calls; or c) Third party directory integration is not allowed.

                Licensing Access Manager Basic with WebLogic Suite:

                Access Manager Basic is a version of Oracle Access Manager that is available in licenses for the following Oracle products: Oracle Internet Application Server Standard Edition, Oracle Internet Application Server Standard Edition One, Oracle Internet Application Server Enterprise Edition, Oracle Forms and Reports. The license for each edition of Oracle Internet Application Server enables the right to use of the Oracle Access Manager Basic license. Oracle Access Manager Basic is only for providing single sign-on capabilities to Oracle Internet Application Server and for custom Java applications previously developed for Oracle Containers for Java EE (OC4J). Oracle Access Manager Basic license rights are also granted to Oracle Forms and Reports running on WebLogic Server. Oracle WebLogic Suite licenses include the right to make use of Internet Application Server Enterprise Edition and Forms and Reports. Thus, WebLogic Suite includes the right to make use of Access Manager Basic.

                It was assumed that Access Manager is used in conjunction with WebCenter Portal.

                Action: You are requested to confirm if the component(s) is/ are are only installed or actually in use on the respective servers. If the components are in use, you are requested to specify for what specific purpose these components are in use. If these components are only installed, it is recommended to remove the components from your servers, since Oracle requires you to license the software once it is "installed and/or running".
                """,
            ),
        },
        # Notes for Management Packs
        'Oracle Middleware - Management Packs Declared Usage': {
            'height': 165,
            'content': textwrap.dedent(
                """
                As per your declaration in the Zyncc Workflow Questionnaire, the management pack(s) below is/are deployed on a number of servers:

                    WebLogic Server Management Pack Enterprise Edition
                    SOA Management Pack Enterprise Edition
                    Management Pack for Oracle Coherence
                    Management Pack for GoldenGate
                    Cloud Management Pack for Oracle Fusion Middleware
                    Management Pack for Oracle Data Integrator

                The deployment and usage of Middleware Management Packs are not always detectable based on the analyzed script output. The deployment and use of the management pack(s) and the associated license requirements is, as such, solely based on your declaration.
                """,
            ),
        },
        'Oracle Middleware - Management Packs Entitlements': {
            'height': 180,
            'content': textwrap.dedent(
                """
                As per your Software Entitlements Overview (SEO), you own entitlements to the following management pack(s):

                    WebLogic Server Management Pack Enterprise Edition
                    SOA Management Pack Enterprise Edition
                    Management Pack for Oracle Coherence
                    Management Pack for GoldenGate
                    Cloud Management Pack for Oracle Fusion Middleware
                    Management Pack for Oracle Data Integrator

                The deployment and usage of Middleware Management Packs are not always detectable based on the analyzed script output. The deployment and use of the management pack(s) and the associated license requirements is, as such, solely based on your declaration.

                Action: You are requested to confirm if any of these Management Packs are in use and if so on what servers.
                """,
            ),
        },
        # Notes for WebCenter Products
        'Oracle Middleware - WebCenter Portal Restricted Use Rights': {
            'height': 320,
            'content': textwrap.dedent(
                """
                For the WebCenter Portal servers, a number of restricted use rights have been considered for WebCenter Content and SOA Suite components.

                Action: You are requested to confirm if indeed the restrictions below are applicable or not.

                <<Do note that for WebCenter Content we have found a more extensive configuration - WebCenter Content Server, WebCenter Universal Content Management components, alongside WCC/ UCM WebLogic clusters. You are requested to confirm if this type of configuration is applicable for the restrictions described for WebCenter Content below.>>

                Restricted Use: A license to Oracle WebCenter Portal includes a restricted use license to Oracle WebCenter Content. Use of Oracle WebCenter Content is restricted to storing and managing all content that is delivered as part of Oracle WebCenter Portal website, application, or portal.

                Restricted Use: A license to Oracle WebCenter Portal includes a restricted use license to Oracle SOA Suite. Use of Oracle SOA Suite is restricted to Oracle Web Services Manager (OWSM): Use of OWSM is restricted to securing authentication between Oracle WebCenter Portal components. This includes using OWSM security policies when interacting with Oracle WebCenter web service interfaces. Authoring and management tooling is limited to the capabilities delivered with the base Oracle WebCenter Portal console screens. New policies may be authored with command line and scripting tools only. The use of OWSM is further limited to enforcing message-level security between Oracle WebCenter Portlet Producers and WebCenter Portlet Consumers and securing interactions between Oracle WebCenter Portal components, BPEL Process Manager, and WebCenter Portal Discussions Server."

                Restricted Use: A license to Oracle WebCenter Portal includes a restricted use license to Oracle SOA Suite. Use of Oracle SOA Suite is restricted to BPEL Process Manager: Use of Oracle BPEL Process Manager is restricted to running existing deployed processes and responding to requests that require user input delivered inside of Oracle WebCenter Portal application or portal. However, the ability to define, deploy, and run new BPEL processes is allowed provided that all process
                endpoints exist entirely within Oracle WebCenter Portal delivered components. The modification of document BPEL processes included with the content repository can also be integrated with existing BPEL processes. The pre-built BPEL portlet and task flows, which enable viewing of a user's worklist items from any combination of backend BPEL servers, is also included.
                """,
            ),
        },
        # Notes for GlassFish Server
        'Oracle Middleware - GlassFish Server Detected Evidences': {
            'height': 65,
            'content': textwrap.dedent(
                """
                GlassFish Server evidences are detected on a number of servers. Oracle supports a commercial and an open source GlassFish Server version.

                Action: You are requested to confirm if this is the open source or commercial installation of GlassFish Server.
                """,
            ),
        },
        # Notes for OEM Configuration
        'Oracle Middleware - Enterprise Manager Installation with Restricted Use Components': {
            'height': 190,
            'content': textwrap.dedent(
                """
                A number of servers do appear to be used for the Oracle Enterprise Manager (OEM). Oracle Enterprise Manager includes a restricted use right to deploy WebLogic Server and Business Intelligence Publisher as per the below:

                "Use of Oracle WebLogic Server with Oracle Enterprise Manager is restricted to servlet functionality. A restricted-use license for WebLogic clustering is included, to support deployment of cluster of Oracle Business Intelligence Publisher servers, only when used with Oracle Enterprise Manager."
                "Use of Oracle Business Intelligence Publisher and Business Intelligence Mobile is restricted to be used for use with Enterprise Manager functions and interfaces only. This restricted BI Publisher license will allow reporting only against the Enterprise Manager repository and against data dictionary (including AWR and AWR Warehousing data) of target databases. In order to report against other data sources, it is required to obtain a Full Use license for Business Intelligence Publisher."
                Action: You are requested to validate and confirm back if:

                WebLogic Server and Business Intelligence Publisher are indeed used solely for supporting Enterprise Manager.
                """,
            ),
        },
        'Oracle Middleware - Enterprise Manager Installation with Non-Restricted Use Components': {
            'height': 235,
            'content': textwrap.dedent(
                """
                A number of servers do appear to be used for the Oracle Enterprise Manager (OEM). Oracle Enterprise Manager includes a restricted use right to deploy WebLogic Server, Business Intelligence Publisher and Business Intelligence Mobile as per the following restrictions:

                "Use of Oracle WebLogic Server with Oracle Enterprise Manager is restricted to servlet functionality. A restricted-use license for WebLogic clustering is included, to support deployment of cluster of Oracle Business Intelligence Publisher servers, only when used with Oracle Enterprise Manager."
                "Use of Oracle Business Intelligence Publisher and Business Intelligence Mobile is restricted to be used for use with Enterprise Manager functions and interfaces only. This restricted BI Publisher license will allow reporting only against the Enterprise Manager repository and against data dictionary (including AWR and AWR Warehousing data) of target databases. In order to report against other data sources, it is required to obtain a Full Use license for Business Intelligence Publisher."

                Besides these components, two additional software components are identified to be installed: Enterprise Scheduler ("ESSAPP") and Web Services Manager ("wsm-pm"). These software components are normally licensed through a SOA Suite for Oracle Middleware license.

                Action: You are requested to validate and confirm back if:

                WebLogic Server and Business Intelligence Publisher are indeed used solely for supporting Enterprise Manager.
                Enterprise Scheduler ("ESSAPP") and Web Services Manager ("wsm-pm") are part of the default Enterprise Manager configuration and if they are only used to support the Enterprise Manager functionalities.
                """,
            ),
        },
        'Oracle Middleware - wlsDomain with Oracle Enterprise Manager (OEM)': {
            'height': 190,
            'content': textwrap.dedent(
                """
                A number of servers do appear to be used for the Oracle Enterprise Manager (OEM). Oracle Enterprise Manager includes a restricted use right to deploy WebLogic Server:

                "Use of Oracle WebLogic Server with Oracle Enterprise Manager is restricted to servlet functionality. A restricted-use license for WebLogic clustering is included, to support deployment of cluster of Oracle Business Intelligence Publisher servers, only when used with Oracle Enterprise Manager."

                Nevertheless, the presence of WebLogic Domain "wlsDomain" has been found on the following machines <LIST OF MACHINE NAMES>. It is not clear from the provided outputs if this domain is being used, and if it is, for what purposes. Please note that if this domain is being used for purposes outside of OEM, a full-use WebLogic Server license is needed.

                Action: Please confirm if you are using wlsDomain, and if so, for what purpose. If you are not using this domain, it is recommended it be uninstalled.
                """,
            ),
        },
        # Notes for E-Business Suite and Dependencies
        'Oracle Middleware - Found or Declared E-Business Suite Customizations': {
            'height': 380,
            'content': textwrap.dedent(
                """
                All Oracle E-Business Suite programs do include the - restricted use - right to make use of the underlying Oracle Internet Application Server Enterprise Edition (including Oracle WebLogic Server Basic Edition) and Oracle Database Enterprise Edition. This restricted use license may only be used to run with the licensed application(s); it cannot be used for any other purposes.

                Any modifications implemented as Java programs (e.g. Java that produces html interface or Java business logic) and/or modifications to forms, reports and/or workbooks (e.g. creation or modification of reports, forms, and/or workbooks), require you to license:

                    1. JDeveloper for the total number of developers who are not licensed for iDS and are building Java Programs using JDeveloper that accesses the existing application schema. JDeveloper is available for download at no charge.
                    2. iDS or Discoverer Desktop Edition for the total number of developers who are performing these modifications.
                    3. iAS EE for the total number of end users or Processors for which the modifications are deployed.
                    4. If deploying client/server workbooks, Discoverer Desktop edition for the total number of users.

                Any customization done at database level (e.g. adding or changing tables, columns, stored procedures and/or triggers) which are part of the standard Oracle eBusiness Suite application schema,  require you to license:

                    1. Database Enterprise Edition for the total number of actual users or Processors.
                    2. iAS EE for the total number of end users or Processors for which the modifications are deployed.
                    3. Programmer and iDS for the total number of developers who are performing these modifications.
                    4. JDeveloper for the total number of developers who are not licensed for iDS and are building Java Programs using JDeveloper that accesses the existing application schema JDeveloper is available for download at no charge.
                    5. If deploying client/server workbooks, Discoverer Desktop edition for the total number of users.

                As a result of our analysis, customization have been identified and/or declared at the <<database/middleware>> level, through the <<custom module "XXOM Custom Application">>. As such the associated license requirements are taken into account.

                For more details, please see as well the Oracle Application Licensing Table.
                """,
            ),
        },
        'Oracle Middleware - Assumed E-Business Suite Customizations': {
            'height': 380,
            'content': textwrap.dedent(
                """
                All Oracle E-Business Suite programs do include the - restricted use - right to make use of the underlying Oracle Internet Application Server Enterprise Edition (including Oracle WebLogic Server Basic Edition) and Oracle Database Enterprise Edition. This restricted use license may only be used to run with the licensed application(s); it cannot be used for any other purposes.

                Any modifications implemented as Java programs (e.g. Java that produces html interface or Java business logic) and/or modifications to forms, reports and/or workbooks (e.g. creation or modification of reports, forms, and/or workbooks), require you to license:

                    1. JDeveloper for the total number of developers who are not licensed for iDS and are building Java Programs using JDeveloper that accesses the existing application schema. JDeveloper is available for download at no charge.
                    2. iDS or Discoverer Desktop Edition for the total number of developers who are performing these modifications.
                    3. iAS EE for the total number of end users or Processors for which the modifications are deployed.
                    4. If deploying client/server workbooks, Discoverer Desktop edition for the total number of users.

                Any customization done at database level (e.g. adding or changing tables, columns, stored procedures and/or triggers) which are part of the standard Oracle eBusiness Suite application schema,  require you to license:

                    1. Database Enterprise Edition for the total number of actual users or Processors.
                    2. iAS EE for the total number of end users or Processors for which the modifications are deployed.
                    3. Programmer and iDS for the total number of developers who are performing these modifications.
                    4. JDeveloper for the total number of developers who are not licensed for iDS and are building Java Programs using JDeveloper that accesses the existing application schema JDeveloper is available for download at no charge.
                    5. If deploying client/server workbooks, Discoverer Desktop edition for the total number of users.

                Due to a lack of any declaration regarding customizations, these customizations have been assumed, and such as, IDS and/or Programmer licenses have taken into account.
                Action: You are requested to verify if this is indeed the case, however, as this may change your compliance.

                For more details, please see as well the Oracle Application Licensing Table.
                """,
            ),
        },
        'Oracle Middleware - Internet Developer Suite for E-Business Suite Customizations': {
            'height': 55,
            'content': textwrap.dedent(
                """
                Usage for Internet Developer Suite was assumed based on the fact that E-Business Suite suffered modifications at the database/ middleware level, as per the above explanation.
                Action: You are requested to specify the total amount of distinct individuals that are making use of Internet Developer Suite within your organization.
                """,
            ),
        },
        'Oracle Middleware - Programmer for E-Business Suite Customizations': {
            'height': 55,
            'content': textwrap.dedent(
                """
                Usage for Programmer was assumed based on the fact that E-Business Suite suffered modifications at the database level, as per the above explanation.
                Action: You are requested to specify the total amount of distinct individuals that are making use of Programmer within your organization.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server and E-Business Suite': {
            'height': 100,
            'content': textwrap.dedent(
                """
                E-Business Suite licenses include the right to make use of WebLogic Server Basic. If any non-WebLogic Server Basic functionality is used, you are required to license WebLogic Server separately. The list of WebLogic Server functionalities that would trigger full-use licensing can be checked through the following link: Oracle Fusion Middleware Licensing User Manual, pages 1353 - 136 - "WebLogic Server Basic". In this compliance overview, the worst case scenario has been considered. This means that WebLogic Suite licenses have been allocated to all servers making use of Oracle WebLogic to support your Oracle E-Business Suite application.
                If you can validate and confirm back only WebLogic Server Basic features are used and with the sole purpose of supporting the E-Business Suite application, then no WebLogic licenses are required.
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server and E-Business Suite (assumed usage)': {
            'height': 85,
            'content': textwrap.dedent(
                """
                Please note that for a number of servers, no clear evidences of deployed middleware programs have been found within the collected data . Based on your declaration, these are all E-Business Suite (EBS) machines. As a result of this, the assumption has been applied that WebLogic Server and Internet Application Server are also deployed, at least for the purpose of supporting the EBS application. Following the example of the other EBS machines for which middleware components have been detected, WebLogic Suite licenses have been allocated for the above mentioned machines.
                """,
            ),
        },
        # Notes for Middleware for Oracle Applications
        'Oracle Middleware - WebLogic Suite for Oracle Applications': {
            'height': 95,
            'content': textwrap.dedent(
                """
                WebLogic Suite for Oracle Applications includes full use rights to WebLogic Server Enterprise Edition, Java SE Suite (restricted for WebLogic Server, Oracle Containers for J2EE and Coherence. Java SE is included for client applications that access these server components), Internet Application Server Enterprise Edition, Coherence Enterprise Edition, Oracle Web Tier.

                Your existing licenses for WebLogic Suite for Oracle Applications come with a limited use right: <<"This Program may only be used with Your application(s) Oracle E-Business Suite.">>
                Based on the output data provided, WebLogic Suite for Oracle Applications was allocated only on the servers where it is used in association with <<E-Business Suite>> only.
                """,
            ),
        },
        'Oracle Middleware - Technology Foundation for JD Edwards Enterprise One': {
            'height': 70,
            'content': textwrap.dedent(
                """
                A license for Oracle Technology Foundation for JD Edwards EnterpriseOne includes the restricted-use licenses of: Oracle Database Standard Edition, Oracle Internet Application Server Standard Edition, Oracle WebLogic Server Standard Edition, JRockit JVM, Oracle Application Server Portal, Oracle WebCenter Services, Oracle BPEL Process Manager, Oracle Business Activity Monitoring, Oracle Application Server Single Sign-On, Oracle Access Manager Basic, Oracle Application Server Web Cache and Business Intelligence Publisher (formerly XML Publisher).
                """,
            ),
        },
        'Oracle Middleware - WebLogic Server and Metasolv Solution': {
            'height': 75,
            'content': textwrap.dedent(
                """
                An Oracle WebLogic Server Enterprise Edition and Oracle BPEL Process Manager license is included with the following two licensing options for exclusive use with Oracle Communications MetaSolv Solution: Oracle Communications MetaSolv Solution – Application User-Based and Oracle Communications MetaSolv Solution – Subscriber-Based.

                <<Your Metasolv entitlements have different metrics, therefore, WebLogic Server was licensed separately, as WebLogic Server Standard Edition.>>
                """,
            ),
        },
        # Notes for Oracle Middleware Tools
        'Oracle Middleware - Internet Developer Suite': {
            'height': 40,
            'content': textwrap.dedent(
                """
                Action: Please specify the total amount of distinct individuals that are making use of Internet Developer Suite within your organization.
                """,
            ),
        },
        # General Notes
        'Oracle Middleware - Unlicensed Programs': {
            'height': 160,
            'content': textwrap.dedent(
                """
                Please note that a number of middleware products - for which we do not have entitlements records  - have been found to be installed on multiple machines:
                - <<SOA Suite>>
                - <<WebCenter Portal>>
                - <<Business Intelligence Suite Foundation Edition>>
                - <<Management Pack Plus for Identity Management (license which includes the usage for the following deployed components: Access Manager, Adaptive Access Manager, Identity Manager, Internet Directory)>>

                Action: Please confirm if you own additional middleware licenses that have not been provided and which could cover the deployment for the above mentioned programs.

                For more details regarding the installed components, please refer to the "Middleware Configuration" and filter by the name of the above mentioned licenses on the "Licensable Product - Name" column.
                """,
            ),
        },
        'Oracle Middleware - Undetected Products': {
            'height': 110,
            'content': textwrap.dedent(
                """
                Note that no evidences have been detected for the following programs:

                SOA Management Pack Enterprise Edition
                WebLogic Server Management Pack Enterprise Edition
                B2B for ebXML

                Action: Your are requested to validate if the above products are being used or not. If so, please indicate the servers where they are expected to be installed/running.
                """,
            ),
        },
        'Oracle Middleware - Possible Missing Data': {
            'height': 125,
            'content': textwrap.dedent(
                """
                Please note that the deployment and usage as included in this report are for a number of servers only based on running processes and file names which were scanned and captured by the middleware data collection script.
                No other relevant middleware files have been retrieved from these machines.
                Action: While you are licensed for a number of middleware programs which have not been identified as a result of the technical measurement, you are requested to confirm if the below listed middleware programs are indeed no longer deployed and/or used within your organization.

                    <<Licensed Middleware Product 1>>, for which no deployment or use data has been identified.
                    <<Licensed Middleware Product 2>>, for which no deployment or use data has been identified.
                    <<Licensed Middleware Product 3>>, for which no deployment or use data has been identified.
                """,
            ),
        },
        'Oracle Middleware - Weak Evidences': {
            'height': 130,
            'content': textwrap.dedent(
                """
                A number of program files/ evidences were captured by the Middleware Script, which indicate the presence of the following software products: <Product1>, <Product2>, <Product3>.
                The evidences identified are however rather "weak" and do not constitute a "conclusive evidence" and have as such not been taken into account from a license requirement perspective. These identified software components are classified as "weak evidence" in the "Comments" column from the Middleware Configuration tab.

                Action: You are requested to validate and confirm back if:

                The listed programs are indeed installed and/or used on your servers
                If these programs are not installed but not used, you are recommended to remove the associated files from each server.
                """,
            ),
        },
        'Oracle Middleware - Additional Machines': {
            'height': 155,
            'content': textwrap.dedent(
                """
                Based upon the output logfiles provided (WebLogic config.xml and registry.xml files), a number of unknown servers have been identified. These unknown servers may either be:
                    - abstract representations of the actual network machines, as defined by your Administrators,
                    - servers where WebLogic is installed, but for which no output logfiles of the middleware script have been provided.

                For more information, please check the unknown machine names by filtering "additional machine" on the "Comments" column, in the Middleware Configuration tab.

                Action: You are requested to validate and confirm back:
                    - if these servers are actually abstract names linked to the existing provided servers or
                    - if these servers are additional servers with Oracle Middleware programs installed. If so, please be informed that you would be required to license the software installed on those machines as well.
                """,
            ),
        },
        'Oracle Middleware - Products with Restricted Use Rights': {
            'height': 220,
            'content': textwrap.dedent(
                """
                A number of licensable software components have been included as restricted-use license with other licenses. The below listed license allocation was based on the assumption that these components are used restrictively, with the purpose of supporting the use of the products towards which they were allocated. If this would not be the case, these licensable components are required to be licensed separately. More information about the restricted usage of these components, can be found in the Fusion Middleware Licensing User Manual:  https://docs.oracle.com/en/middleware/fusion-middleware/12.2.1.4/fmwlc/licensing-information.pdf.

                Licensable Component - Allocated License

                <<Access Manager (Basic)  - WebLogic Suite>>
                <<WebLogic Server Enterprise Edition - Access Management Suite Plus>>
                <<WebLogic Server Enterprise Edition - WebCenter Content>>
                <<WebLogic Server Standard Edition - Business Intelligence Suite Enterprise Edition Plus>>

                Action: You are requested to confirm that these components are indeed used solely for the purpose of supporting the functionality of the associated programs.

                For details regarding the servers where these components are deployed and the applicable restrictions, please check the "Middleware Configuration" tab on the "Comments" column.
                """,
            ),
        },
        'Oracle Middleware - Unknown Components': {
            'height': 125,
            'content': textwrap.dedent(
                """
                Based upon the output logfiles provided (more specific the <app-deployment> section of the WebLogic config.xml file) the following software components have been identified:
                "<component1>", "<component2>", "<component3>".

                An accurate mapping to a specific licensable product could not be made. As a result of this, it cannot be determined at this stage if these installed software components do have a licensing impact.
                For more information, please check the Middleware Configuration tab, by filtering "unknown component" on the "Comments" column.

                Action: You are requested to provide additional input about the reason why these software components are installed and for what specific business purposes they are used (if used).
                """,
            ),
        },
        'Oracle Middleware - Suspicious Files': {
            'height': 85,
            'content': textwrap.dedent(
                """
                A number of files that have been scanned with the data collection script are listed in the "Suspicious Files" tab. The respective files may indicate the presence of certain components that, if installed on purpose and configured, would trigger additional licensing requirements. On the other hand, by their file paths, they seem to be linked to the WebLogic Administration Console.

                Action: You are requested to validate if the detected files are present in your environment due to installation/ configuration dependencies for your already licensed products or if they have a different purpose.
                """,
            ),
        },
        'Oracle Middleware - Used Sources: FNMS GLAS Outputs': {
            'height': 120,
            'content': textwrap.dedent(
                """
               The current compliance scenario is based on the analysis of the FNMS GLAS outputs. Only the servers where relevant Oracle Middleware components are detected are included in the analysis. Limitations of the GLAS outputs:

                - The only evidence files received (that are relevant for middleware) consisted of "-info.txt" logs, which capture the running processes at the moment of the script scan.
                - Please note that running processes were not reported for all servers for which GLAS evidences were received.
                - No configuration files of the WebLogic Domains were included in the GLAS outputs. Therefore, for the devices where WebLogic Server Standard Edition is allocated, further confirmation from your side is required to determine if WebLogic clustering is used or not.
                """,
            ),
        },
        'Oracle Middleware - Expired Technical Support': {
            'height': 60,
            'content': textwrap.dedent(
                """
                Based on your last Software Entitlements Overview, one/some of your entitlements, <PRODUCT>, has/have expired technical support.
                Customers with unsupported programs are not entitled to download, or receive updates, maintenance releases, patches, telephone assistance, or any other technical support services for unsupported programs. CD packs or programs purchased or downloaded for trial use, use with other supported programs, or purchased or downloaded as replacement media may not be used to update any unsupported programs.
                """,
            ),
        },
        # Notes for Database Servers with Middleware
        'Oracle Middleware - HTTP Server in conjunction with Oracle Database': {
            'height': 90,
            'content': textwrap.dedent(
                """
                A restricted use license for Oracle HTTP Server is included with all Oracle Database Edition (except for Oracle Database Express Edition) when the HTTP Server is running on the same server as the Oracle Database itself.
                Running Oracle HTTP server on a different server requires that other server to be licensed for the use of HTTP server. This can be done either through an Oracle Database license or an Oracle Application Server license.
                In your situation, the deployed Oracle HTTP server component has been licensed as part of the Oracle Database program deployed on the same server.
                """,
            ),
        },
        'Oracle Middleware - Containers for OC4J in conjunction with Oracle Database': {
            'height': 90,
            'content': textwrap.dedent(
                """
                A restricted use license for Oracle Application Server Containers for J2EE (OC4J) is included with all Database editions (except for Oracle Database Express Edition).
                This embedded version is provided solely to support Oracle Enterprise Manager (Database and Cloud Control), Advanced Queuing Servlet, Ultra Search, and Application Express, and may not be used or deployed for other purposes.

                For the Database servers where OC4J is detected, it is assumed that the above restrictions are respected. You are requested to validate if this is the case or not.
                """,
            ),
        },
        'Oracle Middleware - Warehouse Builder': {
            'height': 170,
            'content': textwrap.dedent(
                """
                Warehouse Builder (OWB) 11gR2 is pre-installed with Oracle Database 11gR2, and can be installed and used alongside Oracle Database 10gR2 and 11gR1.
                The Oracle Database license permits the use of OWB basic ETL features. Since OWB 10.2, many features of Warehouse Builder require the Oracle Data Integrator Enterprise Edition license or other licenses.
                The OWB feature groups are:
                (a) Basic ETL is a basic set of ETL capabilities suitable for building simple data warehouses. (Also called Core ETL. Corresponds approximately to the Warehouse Builder 10gR1 feature set.). Required License: Oracle Database SE or EE or SE1;
                (b) Enterprise ETL is an advanced functionality for enterprise data warehousing and data integration projects. Required License:  Data Integrator Enterprise Edition;
                (c) Application Adapters for OWB provides connectivity to SAP and Oracle ERP applications. (Previously called OWB Application Connectors.). Required License: Application Adapters for Warehouse Builder.

                Action: You are requested to validate which Warehouse Builder feature group is used in order to determine if additional licenses are required.
                """,
            ),
        },
        # Notes for Data Integration Technologies
        'Oracle Middleware - Data Integrator Compliance': {
            'height': 155,
            'content': textwrap.dedent(
                """
                Oracle Data Integrator Enterprise Edition components and running processes have been identified on a number of middleware servers. As per the Processor metric definition:

                "For the purposes of the following programs: Data Integrator Enterprise Edition, Data Integrator Enterprise Edition for Oracle Applications, Data Integrator for Oracle Business Intelligence, Data Integrator for Big Data, and Application Adapters for Data Integration, only the processor(s) where the data transformation processes are executed must be counted for the purposes of determining the number of licenses required."

                Action: You are requested to validate and confirm back:
                - the names of the target database servers where the data transformation processes are executed, in order to determine the license compliance for the ODI programs.

                In case that these database servers are not part of the scope for the current Software Compliance Review, additional hardware details will be required from your side.
                """,
            ),
        },
        'Oracle Middleware - GoldenGate Confirmed Usage': {
            'height': 160,
            'content': textwrap.dedent(
                """
                As per your declaration in the Zyncc Workflow, Oracle GoldenGate is used. As per the Processor metric definition:

                "For the purposes of the following program: Oracle GoldenGate and Oracle GoldenGate for Oracle Applications, only (a) the processors running the Oracle database from which you capture data and (b) the processors running the Oracle database where you will apply the data must be counted for the purpose of determining the number of licenses required."

                Action: You are requested to validate and confirm back:
                - the names of the target database servers from which you capture data
                - the names of the database servers where you apply the data

                In case that these database servers are not part of the scope for the current Software Compliance Review, additional hardware details will be required from your side.
                """,
            ),
        },
        'Oracle Middleware - GoldenGate Entitlements': {
            'height': 130,
            'content': textwrap.dedent(
                """
                As per our records, you are entitled to use the following Oracle GoldenGate programs:

                GoldenGate
                GoldenGate Foundation Suite

                Action: If the programs are indeed being used, you are requested to validate and confirm back:
                - the names of the target database servers from which you capture data
                - the names of the database servers where you apply the data
                """,
            ),
        },
        # Notes for Traffic Director
        'Oracle Middleware - Traffic Director': {
            'height': 70,
            'content': textwrap.dedent(
                """
                Based on the existing evidences, an otd_domain for WebLogic is configured, which would indicate a Traffic Director configuration.
                Action: You are requested to confirm if Traffic Director is indeed used on this machine and for what purposes. Based on your input, the compliance for the machine(s) where the domain is deployed might change.
                """,
            ),
        },
    },
    # Notes for Java Analysis
    'Oracle Java - Notes & Identified Risks': {
        'Oracle Java - Versions': {
            'height': 170,
            'content': textwrap.dedent(
                """
                Note that there are multiple machines for which the java component version is not available or is incomplete and/or the update patch is not visible in the provided data. In these cases, where possible, the Java versions have been assumed to be:
                    - subject to the "Oracle Binary Code License Agreement for the Java SE Platform Products and JavaFX" terms, and were not counted as licensable usage - "Component Version" (column M) cells are blank (in Java Software Components tabs).

                Please note that the following Java Releases and updates are subject to the Oracle Technology Network licensing and require a license for any production use:
                    - after Java version 5u22 - all higher updates of Release 5,
                    - after Java version 6u45 - all higher updates of Release 6,
                    - after Java version 7u80 - all higher updates of Release 7,
                    - after Java version 8u202 - all higher updates of Release 8,
                    - starting with Release 11 - all releases and updates until version 17.
                """,
            ),
        },
        'Oracle Middleware Evidences': {
            'height': 90,
            'content': textwrap.dedent(
                """
                Please note that on a number of devices, Oracle Fusion Middleware licensable components have been detected for the following products:
                <<MW Product 1>>
                <<MW Product 2>>

                If further information is desired, please reach out to your assigned Consultant.
                """,
            ),
        },
        'Oracle Java under BCLA License Agreement': {
            'height': 225,
            'content': textwrap.dedent(
                """
                As per the BCLA license agreement, you may use the BCLA versions and updates for both production and non-production purposes, without a license fee. However, the use of Java Commercial Features (Flight Recorder, Mission Control, Usage Tracking, Advanced Management Console, Deterministic Garbage Collector, Enterprise Installer) does require Java licenses if you use them for production and commercial purposes.

                paragraph "LICENSE TO USE",  "Oracle grants you a non-exclusive, non-transferable, limited license without license fees to reproduce and use internally the Software complete and unmodified for the sole purpose of running Programs. THE LICENSE SET FORTH IN THIS SECTION 2 DOES NOT EXTEND TO THE COMMERCIAL FEATURES. YOUR RIGHTS AND OBLIGATIONS RELATED TO THE COMMERCIAL FEATURES ARE AS SET FORTH IN THE SUPPLEMENTAL TERMS ALONG WITH ADDITIONAL LICENSES FOR DEVELOPERS AND PUBLISHERS."

                As per paragraph "A. COMMERCIAL FEATURES", "You may not use the Commercial Features for running Programs, Java applets or applications in your internal business operations or for any commercial or production purpose, or for any purpose other than as set forth in Sections B, C, D and E of these Supplemental Terms. If You want to use the Commercial Features for any purpose other than as permitted in this Agreement, You must obtain a separate license from Oracle."

                We recommend validating, for servers/ workstations marked as "BCLA" on the "Java Profile" column if any Commercial Features are in use.
                """,
            ),
        },
        'Oracle Java under OTN License Agreement': {
            'height': 225,
            'content': textwrap.dedent(
                """
                As per the Oracle Technology Network license agreement, paragraph "License Rights and Restrictions", you are allowed to use the non-public versions and updates of Java only for "personal use, development use, Oracle Approved Products Use and/or Oracle Cloud Infrastructure use. You may allow Your Contractor(s) to use the Programs, provided they are acting on Your behalf to exercise license rights granted in this Agreement and further provided that You are responsible for their compliance with this Agreement in such use. You will have a written agreement with Your Contractor(s) that strictly limits their right to use the Programs and that otherwise protects Oracle's intellectual property rights to the same extent as this Agreement. You may make copies of the Programs to the extent reasonably necessary to exercise the license rights granted in this Agreement."

                You may not:
                - remove or modify any Program markings or any notice of Oracle's or a licensor's proprietary rights;
                - make the Programs available in any manner to any third party (other than Contractors acting on Your behalf as set forth in this Agreement);
                - assign this Agreement or distribute, give, or transfer the Programs or an interest in them to any third party, except as expressly permitted in this Agreement for Contractors (the foregoing shall not be -  - construed to limit the rights You may otherwise have with respect to Separately Licensed Third Party Technology);
                - cause or permit reverse engineering (unless required by law for interoperability), disassembly or decompilation of the Programs; and
                - create, modify, or change the behavior of, classes, interfaces, or subpackages that are in any way identified as "java", "javax", "sun", “oracle” or similar convention as specified by Oracle in any naming convention designation.
                """,
            ),
        },
        'Oracle Java - Used Evidences': {
            'height': 150,
            'content': textwrap.dedent(
                """
                This report comprises the results of the Java Full analysis, which is based on:
                - outputs collected with Oracle Java Collection Script. The analysis methodology is based on identifying the use of technical components of Java, the version (where identifiable), and the use of Commercial Features of Java. This is done by looking at the running processes or directory paths on the machine.
                    NOTES:
                        - only the machines where Java/ Fusion Middleware components and/or Java Commercial Features (usage only) were detected are included in the report.
                - results from the SAM Tool exports, as provided by you, to determine the installations of the OTN Java versions - which require licensing.
                    NOTES:
                        - the installations of the commercial features were not considered in this report, since all of them are installed by default with the java installer. Commercial Features are required to be licensed only if their are actively used.
                """,
            ),
        },
        'Oracle Java - Distribution Information': {
            'height': 95,
            'content': textwrap.dedent(
                """
                Note that usually in third party java distributions, the publisher is mentioned as part to the java component name that is visible in the running processes/ installation evidences. However, there are multiple machines and java components where this information is not available. Therefore, the publisher was assumed based on either:
                    - the program documentation which specifies what potential java distributions can be used by the application that triggered the respective Java component.
                    - assumed to be Oracle in order to cover the worst case scenario.

                The cells were highlighted in yellow in the Java Details tabs.
                """,
            ),
        },
        'Oracle Java - Licenses': {
            'height': 85,
            'content': textwrap.dedent(
                """
                The Java versions that are ruled by the Oracle Technology Network (OTN) license agreement and that are deployed in production, or the use of Java Commercial Features in production are licensed with Java SE Subscription for servers and Java SE Desktop Subscription for workstations.
                Since information about the devices role (production/ non-production) is not available, all devices where licensable Java components are detected were considered to be for production use.

                You are requested to confirm the role of the licensed devices.
                """,
            ),
        },
    },
}


def create_standard_comments_sheet(report: ExcelReport):
    """Create a sheet in the fmw_details report that contains standard comments for clients."""
    comments_sheet = report.add_raw_sheet('Notes')
    comments_sheet.hide_gridlines(2)
    comments_sheet.set_column(0, 0, width=1)
    comments_sheet._current_row += 1

    report.add_logo_to_cell(comments_sheet, comments_sheet._current_row, comments_sheet._column_offset)
    comments_sheet.set_row(comments_sheet._current_row, height=72)

    comments_sheet.write(
        comments_sheet._current_row,
        comments_sheet._column_offset,
        TITLE,
        report.get_or_create_format(FormatName.COMMENTS_TITLE),
    )
    comments_sheet._current_row += 2

    for heading, subsections in COMMENTS.items():
        comments_sheet.write(
            comments_sheet._current_row,
            comments_sheet._column_offset,
            heading,
            report.get_or_create_format(FormatName.COMMENTS_MAIN_HEADER),
        )
        comments_sheet._current_row += 2

        for subheading, subsection in subsections.items():
            if subheading:
                comments_sheet.write(
                    comments_sheet._current_row,
                    comments_sheet._column_offset,
                    subheading,
                    report.get_or_create_format(FormatName.COMMENTS_SUB_HEADER),
                )
                comments_sheet._current_row += 1
            comments_sheet.write(
                comments_sheet._current_row,
                comments_sheet._column_offset,
                subsection['content'].strip(),
                report.get_or_create_format(FormatName.COMMENTS_CONTENT),
            )
            comments_sheet.set_row(comments_sheet._current_row, height=subsection['height'])
            comments_sheet._current_row += 2

        comments_sheet._current_row += 1

    # Use fixed width for the column containing all comments
    comments_sheet._column_widths[comments_sheet._column_offset] = 160


# %%
def generate_fmw_details_report():
    with ExcelReport('6_fmw_details.xlsx', sequential=False, use_cell_variants=False) as report:
        fmw_details_report = filter_view(get_fmw_details_view(), MIDDLEWARE_DETAILS_HEADERS)
        middleware_sheet = report.add_styled_nested_data_sheet(
            **fmw_details_report,
            name='Middleware Configuration',
            export_parquet=True,
        )
        middleware_sheet.write(1, 11, MIDDLEWARE_TITLE, report.get_or_create_format(FormatName.COMMENTS_TITLE))
        create_standard_comments_sheet(report)
    return fmw_details_report


# %%
def run(*args):
    fmw_details_report = generate_fmw_details_report()
    return {'file~6_fmw_details.xlsx': True, 'fmw_details_report': fmw_details_report}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
