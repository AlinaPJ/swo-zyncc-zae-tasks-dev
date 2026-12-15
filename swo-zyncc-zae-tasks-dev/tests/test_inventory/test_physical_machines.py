# %%
from taskrunner.test.utils import ZaeTestCase

from inventory import physical_machines


class PhysicalMachinesRepoTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(physical_machines.PhysicalMachineRepo), list(physical_machines.PhysicalMachineRepo))

    def test_naming(self):
        for member in physical_machines.PhysicalMachineRepo:
            with self.subTest(member=member.name):
                manufacturer = member.value['manufacturer']
                family = member.value['family']
                model = member.value['model']
                self.assertEqual(
                    f'{manufacturer}_{family}_{model}'.replace(' ', '_').replace('-', '_').upper(),
                    member.name,
                )
