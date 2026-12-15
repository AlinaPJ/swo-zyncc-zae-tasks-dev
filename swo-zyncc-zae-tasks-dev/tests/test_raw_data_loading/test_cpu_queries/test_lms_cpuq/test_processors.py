# %%
import pandas

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import exceptions
from raw_data_loading.cpu_queries.lms_cpuq import processors


class ProcessorsTest(ZaeTestCase):
    def test_read_table_parstatus(self):
        expected = pandas.DataFrame(
            [['julian', 'beverly', 'leonard']],
            columns=['bashir', 'crusher', 'mccoy'],
        )
        data = processors.read_table_parstatus(
            header='Bashir  Crusher     McCoy   ',
            column_format='======  ========    ========',
            body='julian  beverly     leonard ',
            column_names=['bashir', 'crusher', 'mccoy'],
        )
        pandas.testing.assert_frame_equal(expected, data)

    def test_prtdiag_io_devices_parsing_invalid_combinations(self):
        combinations = [
            (
                'variant_1',
                ['bashir', 'crusher', 'emh', 'pulaski', 'mccoy', 'phlox'],
                ['phlox', 'bones'],
                'Too many top elements',
            ),
            (
                'variant_1',
                ['bashir', 'crusher', 'emh'],
                ['phlox', 'bones'],
                'Too few top elements',
            ),
            (
                'variant_2',
                ['bashir', 'crusher', 'emh', 'pulaski', 'mccoy', 'phlox', 'julian'],
                ['phlox', 'bones'],
                'Too many top elements',
            ),
            (
                'variant_2',
                ['bashir', 'crusher'],
                ['phlox', 'bones'],
                'Too few top elements',
            ),
            (
                'variant_2',
                ['bashir', 'crusher', 'pulaski', 'emh mk 1 beta', 'mccoy'],
                ['phlox', 'bones'],
                'Fourth top element splits into too many',
            ),
            (
                'variant_2',
                ['emh mk 1', 'bashir', 'crusher', 'pulaski', 'mccoy'],
                ['phlox', 'bones'],
                'First top element splits into too many',
            ),
            (
                'variant_2',
                ['bashir', 'crusher', 'emh', 'pulaski'],
                ['phlox', 'bones'],
                'First element split into too few',
            ),
            (
                'variant_2',
                ['julian bashir', 'crusher', 'emh mk 1 beta', 'pulaski'],
                ['phlox', 'bones'],
                'Third top element splits into too many',
            ),
            (
                'variant_3',
                ['bashir', 'crusher', 'emh', 'pulaski', 'mccoy', 'phlox'],
                ['phlox', 'bones'],
                'Too many top elements',
            ),
            (
                'variant_3',
                ['bashir'],
                ['phlox', 'bones'],
                'Too few top elements',
            ),
            (
                'variant_3',
                ['PCIX', 'bashir', 'crusher', 'emh'],
                ['phlox', 'bones'],
                'PCIX in first top element',
            ),
            (
                'variant_3',
                ['bashir', 'crusher', 'emh'],
                ['phlox', 'bones'],
                'No PCIX in first top element',
            ),
        ]
        for variant, top_elements, bottom_elements, reason in combinations:
            with self.subTest(reason):
                with self.assertRaises(exceptions.MappingKeyNotFoundError):
                    processors.prtdiag_io_devices_parsing(variant, top_elements, bottom_elements)

    def test_prtdiag_io_devices_parsing_v1_test1(self):
        expected_top_kwargs = {
            'bus_type': 'pci',
            'freq_mhz': '66',
            'slot': 'PCI0',
            'name': 'SUNW,XVR-100 (display)',
            'model': 'SUNW,375-3181',
        }
        expected_bottom_kwargs = {
            'status': 'okay',
            'path': '/pci@1d,700000/SUNW,XVR-100@1',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_1',
            top_elements=['pci', '66', 'PCI0', 'SUNW,XVR-100 (display)', 'SUNW,375-3181'],
            bottom_elements=['okay', '/pci@1d,700000/SUNW,XVR-100@1'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v1_test2(self):
        expected_top_kwargs = {
            'bus_type': 'pci',
            'freq_mhz': '66',
            'slot': 'MB',
            'name': 'pci108e,1648 (network)',
        }
        expected_bottom_kwargs = {
            'status': 'okay',
            'path': '/pci@1d,700000/network@2,1',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_1',
            top_elements=['pci', '66', 'MB', 'pci108e,1648 (network)'],
            bottom_elements=['okay', '/pci@1d,700000/network@2,1'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test1(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/SASHBA1',
            'bus_type': 'PCIE',
            'name': 'scsi-pciex1000,87',
            'model': 'LSI,2308_2',
            'max_speed_per_width': '8.0GT/x4',
            'current_speed_per_width': '8.0GT/x4',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/MB/SASHBA1', 'PCIE', 'scsi-pciex1000,87', 'LSI,2308_2', '8.0GT/x4', '8.0GT/x4'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test2(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/PCIE4',
            'bus_type': 'PCIE',
            'name': 'network-pciex8086,1528',
            'model': 'ATO:7070007, PTO:7070005',
            'max_speed_per_width': '5.0GT/x8',
            'current_speed_per_width': '5.0GT/x8',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=[
                '/SYS/MB/PCIE4',
                'PCIE',
                'network-pciex8086,1528',
                'ATO:7070007, PTO:7070005 5.0GT/x8',
                '5.0GT/x8',
            ],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test3(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/PCIE2',
            'bus_type': 'PCIE',
            'name': 'network-pciex8086,1521',
            'model': 'SUNW,pcie-igb',
            'max_speed_per_width': '5.0GT/x4',
            'current_speed_per_width': '5.0GT/x4',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/MB/PCIE2', 'PCIE', 'network-pciex8086,1521', 'SUNW,pcie-igb 5.0GT/x4', '5.0GT/x4'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test4(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/SASHBA1',
            'bus_type': 'PCIE',
            'name': 'scsi-pciex1000,87',
            'model': None,
            'max_speed_per_width': '8.0GT/x4',
            'current_speed_per_width': '8.0GT/x4',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/MB/SASHBA1', 'PCIE', 'scsi-pciex1000,87', '8.0GT/x4', '8.0GT/x4'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test5(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/CM1/CMP/IOS0',
            'bus_type': 'PCIX',
            'name': 'network-pciex8086,10fb',
            'model': 'X1109a-z/1109a-z',
            'max_speed_per_width': None,
            'current_speed_per_width': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/MB/CM1/CMP/IOS0 PCIX', 'network-pciex8086,10fb', 'X1109a-z/1109a-z', '--', '--'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test6(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/CM1/CMP/IOS0',
            'bus_type': 'PCIX',
            'name': 'network-pciex8086,10fb',
            'max_speed_per_width': '5.0GT/x8',
            'current_speed_per_width': '5.0GT/x8',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/MB/CM1/CMP/IOS0 PCIX', 'network-pciex8086,10fb', '5.0GT/x8', '5.0GT/x8'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test7(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/CM1/CMP/IOS0',
            'bus_type': 'PCIX',
            'name': 'network-pciex8086,10fb',
            'model': 'X1109a-z/1109a-z',
            'max_speed_per_width': '5.0GT/x8',
            'current_speed_per_width': '5.0GT/x8',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=[
                '/SYS/MB/CM1/CMP/IOS0 PCIX',
                'network-pciex8086,10fb',
                'X1109a-z/1109a-z 5.0GT/x8',
                '5.0GT/x8',
            ],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test8(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/RISER2/PCIE2',
            'bus_type': 'PCIE',
            'name': 'network-pciex8086,1528',
            'model': 'ATO:7070007, PTO:7070005',
            'max_speed_per_width': '5.0GT/x8',
            'current_speed_per_width': '5.0GT/x8',
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@302/pci@1/pci@0/pci@12/network@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=[
                '/SYS/MB/RISER2/PCIE2 PCIE',
                'network-pciex8086,1528',
                'ATO:7070007, PTO:7070005 5.0GT/x8',
                '5.0GT/x8',
            ],
            bottom_elements=['/pci@302/pci@1/pci@0/pci@12/network@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v2_test9(self):
        expected_top_kwargs = {
            'slot': '/SYS/RIO/NM/10GE7',
            'bus_type': 'NIUSL',
            'name': 'network-SUNW,niusl-kt',
            'max_speed_per_width': None,
            'current_speed_per_width': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@3c0/pci@1/pci@0/pci@2/scsi@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_2',
            top_elements=['/SYS/RIO/NM/10GE7 NIUSL network-SUNW,niusl-kt', '--', '--'],
            bottom_elements=['/pci@3c0/pci@1/pci@0/pci@2/scsi@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test1(self):
        expected_top_kwargs = {
            'slot': 'MB',
            'bus_type': 'PCIE',
            'name': 'network-pciex108e,abcd',
            'model': 'SUNW,pcie-2xgf',
            'speed': '2.5GTx8',
        }
        expected_bottom_kwargs = {
            'status': 'disabled',
            'path': '/pci@500/pci@0/pci@9/network@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['MB', 'PCIE', 'network-pciex108e,abcd', 'SUNW,pcie-2xgf', '2.5GTx8'],
            bottom_elements=['disabled', '/pci@500/pci@0/pci@9/network@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test2(self):
        expected_top_kwargs = {
            'slot': 'MB',
            'bus_type': 'PCIX',
            'name': 'usb-pciclass,0c0310',
            'model': None,
            'speed': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@500/pci@0/pci@9/network@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['MB', 'PCIX', 'usb-pciclass,0c0310', '--'],
            bottom_elements=['/pci@500/pci@0/pci@9/network@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test3(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/PCIE-IO/USB',
            'bus_type': 'PCIX',
            'name': 'usb-pciclass,0c0310',
            'speed': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['/SYS/MB/PCIE-IO/USBPCIX', 'usb-pciclass,0c0310', '--'],
            bottom_elements=['/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test4(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB-IO/USB',
            'bus_type': 'PCIE',
            'name': 'usb-pciclass,0c0310',
            'speed': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['/SYS/MB-IO/USBPCIE', 'usb-pciclass,0c0310', '--'],
            bottom_elements=['/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test5(self):
        expected_top_kwargs = {
            'slot': '/SYS/MB/PCIE-IO/USB',
            'bus_type': 'PCIX',
            'name': 'usb-pciclass,0c0310',
            'speed': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['/SYS/MB/PCIE-IO/USB PCIX usb-pciclass,0c0310', '--'],
            bottom_elements=['/pci@400/pci@2/pci@0/pci@f/pci@0/usb@0'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_prtdiag_io_devices_parsing_v3_test6(self):
        expected_top_kwargs = {
            'slot': '/SYS/PM0/CMP0/NIU_CORE',
            'bus_type': 'NIUMX',
            'name': 'network-SUNW,niusl-kt',
            'speed': None,
        }
        expected_bottom_kwargs = {
            'status': None,
            'path': '/niu@480/network',
        }
        top_kwargs, bottom_kwargs = processors.prtdiag_io_devices_parsing(
            variant='variant_3',
            top_elements=['/SYS/PM0/CMP0/NIU_CORENIUMX network-SUNW,niusl-kt', '--'],
            bottom_elements=['/niu@480/network'],
        )
        self.assertEqual(expected_top_kwargs, top_kwargs)
        self.assertEqual(expected_bottom_kwargs, bottom_kwargs)

    def test_extract_line_information_matched_to_header_without_formatline(self):
        header = 'NAME  HEALTH HEALTH_DETAILS PART_NO. LOCATION   MODEL                         MAX_CLK_SPEED TOTAL_CORES ENABLED_CORES'
        body = (
            'CPU_0 OK     -              060F     P0 (CPU 0) Intel(R) Xeon(R) CPU E5-2699  2.300 GHz       18        NA'
        )

        expected_header_items = [
            'NAME',
            'HEALTH',
            'HEALTH_DETAILS',
            'PART_NO.',
            'LOCATION',
            'MODEL',
            'MAX_CLK_SPEED',
            'TOTAL_CORES',
            'ENABLED_CORES',
        ]
        expected_body_items = [
            'CPU_0',
            'OK',
            '-',
            '060F',
            'P0 (CPU 0)',
            'Intel(R) Xeon(R) CPU E5-2699',
            '2.300 GHz',
            '18',
            'NA',
        ]

        header_items, body_items = processors.extract_line_information_matched_to_header_without_formatline(
            header,
            body,
        )
        self.assertEqual(expected_header_items, header_items)
        self.assertEqual(expected_body_items, body_items)
