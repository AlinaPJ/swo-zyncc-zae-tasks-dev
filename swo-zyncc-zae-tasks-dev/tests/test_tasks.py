# %%
from taskrunner.machinery import import_utils
from taskrunner.test.utils import ZaeTestCase


class TaskTreeTest(ZaeTestCase):
    """Validate the task tree INPUTS and OUTPUTS."""

    override_tasks_path = False

    def setUp(self):
        super().setUp()

        tasks = import_utils.find_tasks()

        # Import paths and get INPUTS and OUTPUTS
        self.inputs = [input_ for task in tasks for input_ in task.inputs]
        self.outputs = [output for task in tasks for output in task.outputs]

    def test_outputs_inputs(self):
        with self.subTest('There are some OUTPUTS and INPUTS'):
            self.assertTrue(self.outputs)
            self.assertTrue(self.inputs)

        with self.subTest('For each INPUT there is a matching OUTPUT'):
            inputs = set(self.inputs)
            outputs = set(self.outputs)
            self.assertTrue(inputs.issubset(outputs), msg=f'Inputs without matching output: {inputs - outputs}')

        with self.subTest('There are no duplicate OUTPUTS'):
            self.assertCountEqual(set(self.outputs), self.outputs)
