from pathlib import Path

from efface.config import attacker_manifest, digest, load, load_all

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"


def test_all_configs_load():
    configs = load_all(CONFIG_DIR)
    assert set(configs) == {
        "generators",
        "attackers",
        "tactics",
        "search",
        "metrics",
        "transfer",
    }


def test_search_config_matches_preregistration():
    search = load(CONFIG_DIR / "search.yaml")
    assert search["beam_width"] == 8
    assert search["max_depth"] == 3
    assert search["semantic_floor"] == 0.80
    assert search["split_seed"] == 20261117


def test_digest_is_stable():
    path = CONFIG_DIR / "search.yaml"
    assert digest(path) == digest(path)
    assert len(digest(path)) == 64


def test_attacker_roles_and_ablation():
    attackers = load(CONFIG_DIR / "attackers.yaml")
    assert set(attackers["attackers"]) == {"qwen36_a3b", "mistral_nemo"}
    for role in ("paraphrase", "translation", "synonyms", "regeneration"):
        assert attackers["roles"][role] in attackers["attackers"]
    assert attackers["roles"]["infill"]["local"] is True
    assert attackers["ablation"]["attacker"] in attackers["attackers"]
    assert attackers["ablation"]["attacker"] != attackers["roles"]["paraphrase"]
    assert attackers["ablation"]["top_chains"] == 5


def test_search_attacker_is_pinned_and_disables_thinking():
    attackers = load(CONFIG_DIR / "attackers.yaml")
    entry = attackers["attackers"]["qwen36_a3b"]
    assert entry["model"] == "nvidia/Qwen3.6-35B-A3B-NVFP4"
    assert len(entry["snapshot"]) == 40
    assert entry["extra_body"]["chat_template_kwargs"]["enable_thinking"] is False
    assert set(entry["pricing_usd_per_mtok"]) >= {"input", "output"}


def test_ablation_attacker_is_a_different_family():
    attackers = load(CONFIG_DIR / "attackers.yaml")
    search = attackers["attackers"][attackers["roles"]["paraphrase"]]
    ablation = attackers["attackers"][attackers["ablation"]["attacker"]]
    assert ablation["family"] != search["family"]


def test_attackers_carry_a_client_timeout_long_enough_for_long_documents():
    attackers = load(CONFIG_DIR / "attackers.yaml")
    for name, entry in attackers["attackers"].items():
        assert entry["timeout"] >= 300, name
        assert entry["max_tokens"] >= 4096, name


def test_attacker_manifest_records_the_pin():
    entry = load(CONFIG_DIR / "attackers.yaml")["attackers"]["qwen36_a3b"]
    manifest = attacker_manifest("qwen36_a3b", entry)
    assert manifest["id"] == "qwen36_a3b"
    assert manifest["model"] == entry["model"]
    assert manifest["snapshot"] == entry["snapshot"]
    assert manifest["precision"] == "nvfp4"
    assert manifest["timeout"] == 300
    assert manifest["max_tokens"] == 4096
    assert manifest["extra_body"]["chat_template_kwargs"] == {"enable_thinking": False}


def test_non_mapping_is_rejected(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("- one\n- two\n", encoding="utf-8")
    try:
        load(path)
    except ValueError as error:
        assert "mapping" in str(error)
    else:
        raise AssertionError("expected ValueError")
