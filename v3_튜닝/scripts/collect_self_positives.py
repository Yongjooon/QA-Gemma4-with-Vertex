#!/usr/bin/env python
"""Phase 3a: Self-generated positive 수집.

현재 모델(Stage C + Phase 1 sampling) 으로 사이트당 N회 high-temperature 생성 →
diversity 점수 기반 best-1 선별 → SFT positive 후보.

이 스크립트는 추론 서버에 대한 HTTP 호출을 가정합니다. 추론 함수는 환경에 맞게
adapt 하세요 (vLLM 직접 호출 / FastAPI endpoint / Vertex AI prediction).

사용법:
    python collect_self_positives.py \\
        --inputs-dir v3_튜닝/data/site_inputs \\
        --out-dir v3_튜닝/data/self_generated \\
        --samples-per-site 8 \\
        --temperature 1.0 \\
        --top-p 0.95

각 사이트 입력 디렉터리에는 다음이 있어야 함:
    <site>/site-summary.json
    <site>/analysis-summary.json

생성 결과:
    <out-dir>/<site>/sample_0.json ... sample_7.json
    <out-dir>/<site>/best.json
    <out-dir>/manifest.json (전체 best 목록 + 점수)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from measure_metrics import measure  # noqa: E402


# ---------------- 추론 호출 ----------------

def infer_via_http(site_summary: dict, analysis: dict, *, temperature: float,
                   top_p: float, max_new_tokens: int, endpoint: str) -> dict:
    """추론 서버 HTTP 호출. 환경에 맞게 수정 필요."""
    import urllib.request
    payload = {
        "summary": site_summary,
        "brief": analysis,
        "options": {
            "max_new_tokens": max_new_tokens,
            "temperature": temperature,
            "top_p": top_p,
        },
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode("utf-8"))


def infer_via_vllm_direct(site_summary: dict, analysis: dict, *, temperature: float,
                          top_p: float, max_new_tokens: int) -> dict:
    """직접 vLLM 호출 (model_service.py 와 같은 머신에서). model_service 가
    sys.path 에 있어야 함."""
    try:
        import model_service  # type: ignore
    except ImportError:
        raise RuntimeError(
            "model_service 를 import 할 수 없습니다. PYTHONPATH 에 추가하거나 "
            "--mode http 로 추론 서버에 호출하세요."
        )
    if not model_service.is_model_loaded():
        model_service.load_model()
    suite, _, _ = model_service.generate_scenarios(
        site_summary, analysis,
        options={"max_new_tokens": max_new_tokens,
                 "temperature": temperature,  # model_service 가 옵션 받도록 패치 가정
                 "top_p": top_p},
    )
    return suite


# ---------------- diversity score ----------------

def diversity_score(suite: dict) -> float:
    """높을수록 좋음. 게이트 지표 가중합."""
    m = measure(suite, None)
    g = m.get("gates", {})
    # step type diversity (max ~5)
    s1 = float(g.get("step_type_diversity_per_scenario", {}).get("value") or 0)
    # unique nodeIds per scenario (typical 0-1)
    s2 = float(g.get("unique_nodeIds_per_scenario", {}).get("value") or 0)
    # category coverage (max ~10)
    s3 = float(g.get("category_coverage", {}).get("value") or 0)
    # reasoning dup rate (lower better)
    s4 = float(g.get("reasoning_duplication_rate", {}).get("value") or 1.0)
    # n_scenarios (3-30 적정)
    n = m.get("n_scenarios", 0)
    n_penalty = 0.0
    if n < 3:
        n_penalty = -5
    elif n > 30:
        n_penalty = -2

    return s1 * 3 + s2 * 5 + s3 * 1.5 - s4 * 3 + n_penalty


# ---------------- main ----------------

def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs-dir", required=True,
                    help="각 사이트 폴더에 site-summary.json + analysis-summary.json 이 있는 디렉터리")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--sites", default="",
                    help="comma-separated. 빈 값이면 inputs-dir 의 모든 폴더")
    ap.add_argument("--samples-per-site", type=int, default=8)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-new-tokens", type=int, default=6144)
    ap.add_argument("--mode", choices=["http", "direct"], default="http")
    ap.add_argument("--endpoint", default=os.getenv("INFER_ENDPOINT", "http://localhost:8000/generate"))
    args = ap.parse_args()

    inputs_dir = Path(args.inputs_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.sites:
        sites = [s.strip() for s in args.sites.split(",") if s.strip()]
    else:
        sites = [p.name for p in inputs_dir.iterdir() if p.is_dir()]

    manifest: dict[str, Any] = {
        "params": vars(args),
        "results": [],
    }

    for site in sites:
        site_dir = inputs_dir / site
        ss_path = site_dir / "site-summary.json"
        as_path = site_dir / "analysis-summary.json"
        if not ss_path.exists() or not as_path.exists():
            print(f"[skip] {site}: 입력 파일 부재")
            continue
        with open(ss_path, encoding="utf-8") as f:
            site_summary = json.load(f)
        with open(as_path, encoding="utf-8") as f:
            analysis = json.load(f)

        site_out = out_dir / site
        site_out.mkdir(parents=True, exist_ok=True)
        samples = []
        for i in range(args.samples_per_site):
            t0 = time.time()
            try:
                if args.mode == "http":
                    suite = infer_via_http(
                        site_summary, analysis,
                        temperature=args.temperature, top_p=args.top_p,
                        max_new_tokens=args.max_new_tokens,
                        endpoint=args.endpoint,
                    )
                else:
                    suite = infer_via_vllm_direct(
                        site_summary, analysis,
                        temperature=args.temperature, top_p=args.top_p,
                        max_new_tokens=args.max_new_tokens,
                    )
            except Exception as e:
                print(f"  [fail] {site} sample {i}: {e}")
                continue
            elapsed = time.time() - t0
            score = diversity_score(suite)
            sample_path = site_out / f"sample_{i}.json"
            with open(sample_path, "w", encoding="utf-8") as f:
                json.dump(suite, f, ensure_ascii=False, indent=2)
            samples.append({"path": str(sample_path), "score": score, "elapsed": elapsed})
            print(f"  {site} sample {i}: score={score:.2f} ({elapsed:.1f}s)")

        if not samples:
            continue
        # best 선별
        samples.sort(key=lambda x: -x["score"])
        best = samples[0]
        # copy best
        with open(best["path"], encoding="utf-8") as f:
            best_suite = json.load(f)
        with open(site_out / "best.json", "w", encoding="utf-8") as f:
            json.dump(best_suite, f, ensure_ascii=False, indent=2)
        manifest["results"].append({
            "site": site,
            "best_score": best["score"],
            "n_samples": len(samples),
            "samples": samples,
        })
        print(f"  [best] {site}: {best['score']:.2f} → {site_out}/best.json\n")

    with open(out_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"\n=== Phase 3a 완료 ===")
    print(f"사이트: {len(manifest['results'])}, manifest: {out_dir / 'manifest.json'}")


if __name__ == "__main__":
    main()
