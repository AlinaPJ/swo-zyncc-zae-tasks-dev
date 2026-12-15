# %%
from sklearn.multioutput import MultiOutputClassifier
from sklearn.naive_bayes import BernoulliNB
from sklearn.preprocessing import MultiLabelBinarizer

from taskrunner.task_utils.utils import registered_lru_cache

from identification.mappings import TRAINING_DATA, TRAINING_TARGETS
from inventory.products import ProductName


def create_data(products):
    """Convert a list of SoftwareProducts into an array that can be used for the classifier."""
    product_names = [product.name for product in products]
    data = [1 if product_name.value in product_names else 0 for product_name in ProductName]
    return data


def get_licenses(data):
    try:
        return True, TRAINING_TARGETS[TRAINING_DATA.index(data)], None
    except ValueError:
        predictor, labels = get_predictor_and_labels()

        results = predictor.predict([data])
        probabilities_by_label = dict(zip(labels.classes_, predictor.predict_proba([data]), strict=True))
        licenses = labels.inverse_transform(results)[0]
        probabilities = tuple(probabilities_by_label[license][0][1] * 100 for license in licenses)

        return False, licenses, probabilities


@registered_lru_cache
def get_predictor_and_labels():
    labels = MultiLabelBinarizer()
    multi_license = labels.fit_transform(TRAINING_TARGETS)

    naive_bayes = BernoulliNB()
    predictor = MultiOutputClassifier(naive_bayes)
    predictor.fit(TRAINING_DATA, multi_license)

    return predictor, labels


def get_licenses_for_products(products):
    return get_licenses(create_data(products))
