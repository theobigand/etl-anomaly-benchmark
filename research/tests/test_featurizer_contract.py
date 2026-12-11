"""The typed tabular featurizer satisfies the versioned featurizer contract (contracts/)."""

from protocol_engine import TypedTabFeaturizer

from contracts.detector import FeaturizerContract


def test_the_typed_tabular_featurizer_satisfies_the_featurizer_contract():
    assert isinstance(TypedTabFeaturizer(), FeaturizerContract)
