# %%
import math
import time

from copy import deepcopy

from zae_data_models import infrastructure, products, relations

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact

from identification import exceptions, validators
from shared import consolidated_paths as paths

path_to_ebs_authorization = paths.ConsolidatedEbsResponsibility.to_authorization


def save_license_product(infrastructure_instance, data, impact, db_handler=db):
    errors = set()
    product_kwargs = deepcopy(data)

    for key, value in list(product_kwargs.items()):
        if callable(value):
            try:
                product_kwargs[key] = value(infrastructure_instance)
            except (MultipleObjectsReturned, ObjectDoesNotExist) as error:
                errors.add(str(error))
                impact = Impact.ERROR
                del product_kwargs[key]

    if '_reliability' in product_kwargs:
        software_product = products.SoftwareProduct(**product_kwargs)
    else:
        software_product = products.SoftwareProduct(**product_kwargs, _reliability=infrastructure_instance._reliability)
    db_handler.save(software_product)
    db_handler.save_relation(software_product, relations.Covers(), infrastructure_instance)

    return errors, impact


def process_identifications(identification_scenarios):
    scenarios_copy = deepcopy(identification_scenarios)
    path_to_product = paths.TO_COVERING_SOFTWARE_PRODUCT

    for section in scenarios_copy:
        start = time.perf_counter()
        section['impact'] = Impact.SUCCESS

        if section['model_class'] is infrastructure.ConsolidatedSoftwareComponent:
            # Ensure the model is not already covered by another SoftwareProduct
            section['filters'][path_to_product] = False
        elif section['model_class'] is infrastructure.ConsolidatedEbsResponsibility:
            # Ensure at least one EbsAuthorization exists for the EbsResponsibility
            section['filters'][path_to_ebs_authorization] = True

        instances = db.filter_iter(
            section['model_class'],
            **section['filters'],
        )

        errors = set()
        objects_without_products = 0
        with db.create_batch() as batch_db:
            for instance in instances:
                validator = section.get('validator', validators.noop)
                try:
                    validator(instance)
                except exceptions.ValidationError as error:
                    objects_without_products += 1
                    errors.add(str(error))
                    section['impact'] = max(section['impact'], error.impact)
                    continue

                new_errors, impact = save_license_product(
                    instance,
                    section['product'],
                    section['impact'],
                    db_handler=batch_db,
                )
                errors.update(new_errors)
                section['impact'] = max(section['impact'], impact)

        section['counts'] = {
            'found_objects': len(instances),
            'objects_without_products': objects_without_products,
        }
        section['errors'] = list(errors)
        section['runtime'] = math.ceil(time.perf_counter() - start)

    return scenarios_copy
