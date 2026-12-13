
import pytest

from aeroco2.data_loader import (
    load_components,
    load_config,
    prepare_components_for_config,
)


def test_data_preparation():
    # 1. CSV-Dateien laden
    config = load_config("data/cabin_configurations_787-9.csv")
    components = load_components("data/cabin_components_787-9_scope.csv")

    # 2. Konfiguration auswählen
    config_series = config.loc[
        config["config_id"] == "dual_class"
    ].iloc[0]

    # 3. Komponenten vorbereiten
    prepared_components = prepare_components_for_config(
        components, config_series
    )

    # 4. Struktur überprüfen
    assert "quantity" in prepared_components.columns
    assert "total_weight" in prepared_components.columns
    assert not prepared_components["quantity"].isna().any()
    assert not prepared_components["total_weight"].isna().any()

    # 5. Weitere fachliche Erwartungen ergänzen
