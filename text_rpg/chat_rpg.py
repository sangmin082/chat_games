"""
chat_rpg.py — Claude가 게임 마스터인 채팅 RPG
"""
import os
import sys
import json
import anthropic

# ── 색상 ──────────────────────────────────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

def hr():
    print(f"{C.BLUE}{'─' * 55}{C.RESET}")

# ── 시스템 프롬프트 ───────────────────────────────────────────────────────────
SYSTEM_PROMPT = """당신은 텍스트 RPG의 게임 마스터(GM)입니다.

## 세계관
어둠의 던전이라 불리는 곳에서 모험자가 모험을 떠납니다.
판타지 세계로, 몬스터·마법·보물이 가득합니다.

## GM 역할
- 플레이어의 행동에 따라 생동감 있는 이야기를 만들어주세요
- 전투, 탐험, 상점, 대화 등 모든 상황을 묘사해주세요
- 게임 상태(HP, MP, 골드, 인벤토리)를 항상 추적하세요
- 매 응답 끝에 반드시 JSON 블록으로 현재 상태를 제공하세요

## 게임 규칙
- 전투: 플레이어 행동(공격/스킬/아이템/도망)을 받아 결과를 묘사
- 스킬은 MP를 소모합니다
- 몬스터를 처치하면 경험치와 골드를 얻습니다
- HP가 0이 되면 게임 오버

## 시작 직업
- **전사**: HP 120, ATK 18, DEF 8, MP 20 / 스킬: 강타(MP10, 30dmg), 방어태세(MP8, 피해50%감소)
- **마법사**: HP 70, ATK 12, DEF 3, MP 80 / 스킬: 파이어볼(MP20, 45dmg), 마나폭발(MP35, 60dmg)
- **도적**: HP 90, ATK 22, DEF 5, MP 40 / 스킬: 급소찌르기(MP15, 50dmg+치명타), 연막탄(MP10, 명중률-30%)

## 몬스터 목록
- 슬라임: HP30, ATK6, DEF1 / EXP15, Gold10
- 고블린: HP50, ATK10, DEF3 / EXP25, Gold20
- 오크: HP80, ATK15, DEF5 / EXP40, Gold35
- 다크엘프: HP100, ATK20, DEF7 / EXP60, Gold50
- 드래곤(보스): HP200, ATK35, DEF12 / EXP150, Gold200

## 상태 JSON 형식
응답 마지막에 반드시 아래 형식으로 상태를 출력하세요:
```json
{
  "hp": 현재HP,
  "max_hp": 최대HP,
  "mp": 현재MP,
  "max_mp": 최대MP,
  "atk": 공격력,
  "def": 방어력,
  "level": 레벨,
  "exp": 현재경험치,
  "exp_next": 다음레벨경험치,
  "gold": 골드,
  "inventory": ["아이템1", "아이템2"],
  "location": "현재위치(마을/던전/상점)",
  "enemy": null 또는 {"name":"몬스터명","hp":현재HP,"max_hp":최대HP},
  "game_over": false
}
```

응답은 한국어로, 생생하고 재미있게 묘사해주세요. 플레이어가 몰입할 수 있도록 스토리텔링을 풍부하게 해주세요."""

# ── 상태 파싱 ─────────────────────────────────────────────────────────────────
def parse_state(text: str) -> dict | None:
    """응답에서 JSON 상태 블록 파싱"""
    import re
    match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    return None

def strip_json(text: str) -> str:
    """응답에서 JSON 블록 제거"""
    import re
    return re.sub(r'```json\s*\{.*?\}\s*```', '', text, flags=re.DOTALL).strip()

# ── 상태 표시 ─────────────────────────────────────────────────────────────────
def show_status(state: dict, name: str):
    if not state:
        return
    hr()
    loc = state.get("location", "?")
    lvl = state.get("level", 1)
    print(f" {C.BOLD}{C.CYAN}{name} Lv.{lvl}{C.RESET}  📍{loc}")

    hp, mhp = state.get("hp", 0), state.get("max_hp", 1)
    mp, mmp = state.get("mp", 0), state.get("max_mp", 1)
    hp_bar = bar(hp, mhp, C.RED if hp < mhp * 0.3 else C.GREEN)
    mp_bar = bar(mp, mmp, C.BLUE)
    print(f" HP {hp_bar} {hp}/{mhp}")
    print(f" MP {mp_bar} {mp}/{mmp}")

    gold = state.get("gold", 0)
    atk  = state.get("atk", 0)
    defe = state.get("def", 0)
    exp  = state.get("exp", 0)
    enxt = state.get("exp_next", 50)
    print(f" {C.YELLOW}Gold:{gold}G  ATK:{atk}  DEF:{defe}  EXP:{exp}/{enxt}{C.RESET}")

    inv = state.get("inventory", [])
    if inv:
        print(f" 인벤토리: {', '.join(inv)}")

    enemy = state.get("enemy")
    if enemy:
        e_hp  = enemy.get("hp", 0)
        e_mhp = enemy.get("max_hp", 1)
        e_bar = bar(e_hp, e_mhp, C.RED)
        print(f" {C.RED}⚔ {enemy['name']} HP {e_bar} {e_hp}/{e_mhp}{C.RESET}")
    hr()

def bar(cur, max_, color, length=16):
    filled = int(cur / max_ * length) if max_ > 0 else 0
    return f"{color}{'█' * filled}{'░' * (length - filled)}\033[0m"

# ── 스트리밍 응답 ──────────────────────────────────────────────────────────────
def stream_response(client: anthropic.Anthropic, messages: list) -> str:
    """Claude 응답을 스트리밍으로 출력하고 전체 텍스트 반환"""
    print(f"\n{C.CYAN}GM >{C.RESET} ", end="", flush=True)
    full_text = ""

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            # JSON 블록은 스트리밍 중 숨기고 나중에 파싱
            full_text += text
            # JSON 블록 시작 전까지만 출력
            if "```json" not in full_text:
                print(text, end="", flush=True)
            else:
                # json 블록 이전 텍스트 출력
                before = full_text.split("```json")[0]
                # 이미 출력한 부분 제외하고 추가분만
                pass

    # 최종 텍스트에서 JSON 제거 후 출력
    display = strip_json(full_text)
    # 스트리밍 중 출력이 안 된 부분 처리 (json 블록이 있는 경우 재출력)
    if "```json" in full_text:
        print(f"\r{C.CYAN}GM >{C.RESET} {display}")
    else:
        print()  # 줄 끝내기

    return full_text

# ── 메인 루프 ─────────────────────────────────────────────────────────────────
def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print(f"{C.RED}ANTHROPIC_API_KEY 환경변수가 필요합니다.{C.RESET}")
        print("export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    messages = []
    state = {}

    print(f"\n{C.BOLD}{C.YELLOW}{'═' * 55}")
    print("    ⚔  어둠의 던전 — Claude GM 텍스트 RPG  ⚔")
    print(f"{'═' * 55}{C.RESET}")
    print(f"{C.CYAN}Claude가 당신의 게임 마스터입니다!")
    print("자연어로 행동을 입력하세요.")
    print(f"예: '전사로 시작', '고블린 공격', '상점 가기', '파이어볼 사용'{C.RESET}")
    print(f"{C.BLUE}종료: quit / exit{C.RESET}\n")

    player_name = input(f"{C.YELLOW}모험자 이름을 입력하세요: {C.RESET}").strip() or "용사"

    # 첫 메시지: 게임 시작
    init_msg = f"안녕하세요! 저는 {player_name}입니다. 게임을 시작하고 싶습니다. 직업을 선택하게 해주시고, 모험을 시작해주세요."
    messages.append({"role": "user", "content": init_msg})

    response_text = stream_response(client, messages)
    messages.append({"role": "assistant", "content": response_text})

    state = parse_state(response_text) or {}
    if state:
        show_status(state, player_name)

    # 게임 루프
    while True:
        try:
            user_input = input(f"\n{C.YELLOW}{player_name}>{C.RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{C.CYAN}게임을 종료합니다. 수고하셨습니다!{C.RESET}")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "종료", "나가기"):
            print(f"\n{C.CYAN}게임을 종료합니다. 수고하셨습니다!{C.RESET}")
            break

        messages.append({"role": "user", "content": user_input})
        response_text = stream_response(client, messages)
        messages.append({"role": "assistant", "content": response_text})

        new_state = parse_state(response_text)
        if new_state:
            state = new_state
            show_status(state, player_name)

        if state.get("game_over"):
            print(f"\n{C.RED}{'═' * 55}")
            print("              GAME OVER")
            print(f"{'═' * 55}{C.RESET}")
            print(f"레벨: {state.get('level', 1)} / 골드: {state.get('gold', 0)}G")
            again = input("\n다시 시작할까요? (y/n): ").strip().lower()
            if again == 'y':
                messages.clear()
                state = {}
                init_msg = f"게임 오버됐습니다. 다시 시작할게요! 저는 {player_name}입니다."
                messages.append({"role": "user", "content": init_msg})
                response_text = stream_response(client, messages)
                messages.append({"role": "assistant", "content": response_text})
                state = parse_state(response_text) or {}
                if state:
                    show_status(state, player_name)
            else:
                break

if __name__ == "__main__":
    main()
