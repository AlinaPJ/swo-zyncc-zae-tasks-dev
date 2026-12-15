# %%
from unittest import expectedFailure

from taskrunner.test.utils import ZaeTestCase

from inventory import cpus


class CpuRepoTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(cpus.CpuRepo), list(cpus.CpuRepo))

    @expectedFailure
    def test_naming(self):
        for member in cpus.CpuRepo:
            with self.subTest(member=member.name):
                manufacturer = member.value['manufacturer']
                family = member.value['family']
                model = member.value['model']
                self.assertEqual(
                    f'{manufacturer}_{family}_{model}'.replace(' ', '_').replace('-', '_').upper(),
                    member.name,
                )
