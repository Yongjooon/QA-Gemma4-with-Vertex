"""yaml 템플릿(.template) → 실제 yaml 렌더.

vertex_jobs/*.yaml.template 안의 ${VAR} 자리표시자를 .env 값으로 치환해
같은 디렉토리에 *.yaml 로 출력한다. *.yaml 은 .gitignore 처리됨.

사용법:
    cp .env.example .env  # 한 번만, 본인 값으로 채우기
    python scripts/render_yamls.py
"""
from __future__ import annotations
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
JOBS_DIR = ROOT / "vertex_jobs"

# .env 로드
def load_env():
    if not ENV_PATH.exists():
        sys.exit(f"ERROR: {ENV_PATH} 없음. .env.example 복사 후 채워주세요.")
    env = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env

def render_one(template_path: Path, env: dict) -> Path:
    text = template_path.read_text(encoding="utf-8")
    # ${VAR} 또는 ${VAR:-default}
    pattern = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)(?::-(.*?))?\}")
    missing = []
    def sub(m):
        name = m.group(1); default = m.group(2)
        if name in env and env[name]:
            return env[name]
        if default is not None:
            return default
        missing.append(name)
        return m.group(0)
    rendered = pattern.sub(sub, text)
    if missing:
        sys.exit(f"ERROR: {template_path.name} 안의 변수가 .env 에 없음: {sorted(set(missing))}")
    out = template_path.with_suffix("")  # .template 제거 → .yaml
    out.write_text(rendered, encoding="utf-8")
    return out

def main():
    env = load_env()
    templates = sorted(JOBS_DIR.glob("*.yaml.template"))
    if not templates:
        sys.exit(f"WARN: {JOBS_DIR}/*.yaml.template 없음.")
    for tpl in templates:
        out = render_one(tpl, env)
        print(f"[OK] {tpl.name} -> {out.name}")
    print(f"\n총 {len(templates)} 개 yaml 렌더 완료. 이 .yaml 파일들은 .gitignore 처리됨.")

if __name__ == "__main__":
    main()
