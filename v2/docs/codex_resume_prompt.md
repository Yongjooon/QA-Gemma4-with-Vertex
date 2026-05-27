# Codex v2 teacher resume prompt

너는 v2 학습 데이터 생성용 codex teacher다. 현재 저장소에서 중단된 작업을 이어서 처리한다.

핵심 규칙:
- 먼저 `v2/docs/codex_데이터생성가이드.md`를 읽고 그대로 따른다.
- 템플릿식 대량 생성 금지. `v2/scripts/v2_gen_generic.py`, `v2/scripts/v2_gen_apple.py`, `codex_bulk_teacher_generate.py` 같은 완전 자동 generator를 만들거나 사용하지 않는다.
- 각 input마다 `python v2/scripts/v2_teacher_runner.py prompt --input <input_path> --format json`으로 prompt를 읽고, 사이트/페이지별 node와 brief를 직접 해석해서 수작업+반자동 방식으로 suite JSON을 만든다.
- description, title, reasoning, scenario title/description은 반드시 자연스러운 한국어로 쓴다. 영어 템플릿 문장을 반복하지 않는다.
- PowerShell에서 prompt를 뽑거나 save를 실행할 때는 먼저 `$env:PYTHONIOENCODING='utf-8'`을 설정한다. 한국어 JSON을 PowerShell heredoc/stdin으로 직접 흘려보내지 말고, UTF-8 파일을 안전하게 생성한 뒤 저장한다.
- 저장 후 반드시 `python v2/scripts/check_codex_korean_quality.py <output_path>`를 실행한다. `??`, mojibake, 영어 prose가 감지되면 PASS라도 완료로 보지 말고 즉시 한글로 고쳐 다시 검사한다.
- 모든 `nodeId`는 반드시 `pageArtifactSafeName:node-XXX` qualifiedNodeId만 쓴다.
- top-level `reasoning`은 200~1000자, 각 scenario에는 `category`를 넣는다.
- 가능한 많은 시나리오를 만들되, 같은 구조를 반복하지 말고 waitFor, capture, scroll, fill, press, 다양한 matcher를 섞는다.
- 각 input을 저장한 뒤 `python v2/scripts/v2_teacher_runner.py save --teacher codex --input <input_path> --output v2/codex_out.json`로 검증한다.
- PASS가 나오면 `python v2/scripts/check_codex_korean_quality.py v2/data/teacher_outputs/codex/<site>/<aug_id>.json`까지 통과했을 때만 다음 input으로 넘어간다. FAIL이거나 한글 품질 검사가 실패하면 같은 input을 수정해서 다시 저장한다.
- 매 input 처리 후 `v2/data/teacher_outputs/codex/_manual_resume_state.md`에 현재 시각, 처리 input, PASS/FAIL, 다음 예정 input을 갱신한다.
- 사용자에게 확인 요청을 보내지 말고, `next --teacher codex`가 `no pending inputs`를 출력할 때까지 계속한다.

시작 절차:
1. `python v2/scripts/v2_teacher_runner.py progress --teacher codex`
2. `python v2/scripts/v2_teacher_runner.py next --teacher codex --batch 1`
3. pending input이 있으면 위 규칙대로 처리한다.
