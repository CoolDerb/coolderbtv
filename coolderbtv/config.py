from pathlib import Path
import yaml
def project_root(): return Path(__file__).resolve().parent.parent
def load_config(path=None):
    p=Path(path) if path else project_root()/"config.yaml"
    return yaml.safe_load(p.read_text()) or {}
