import random
import sys
import time

# ── 색상 ──────────────────────────────────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    WHITE  = "\033[97m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

def p(text, color=C.WHITE, delay=0.03):
    colored = f"{color}{text}{C.RESET}"
    for ch in colored:
        print(ch, end="", flush=True)
        time.sleep(delay)
    print()

def slow(text, color=C.WHITE):
    p(text, color, delay=0.05)

def hr():
    print(f"{C.BLUE}{'─' * 50}{C.RESET}")

# ── 데이터 ────────────────────────────────────────────────────────────────────
CLASSES = {
    "전사": {"hp": 120, "atk": 18, "defense": 8, "mp": 20,  "skills": ["강타", "방어 태세"]},
    "마법사": {"hp": 70,  "atk": 12, "defense": 3, "mp": 80,  "skills": ["파이어볼", "마나 폭발"]},
    "도적": {"hp": 90,  "atk": 22, "defense": 5, "mp": 40,  "skills": ["급소 찌르기", "연막탄"]},
}

SKILLS = {
    "강타":     {"damage": 30, "mp_cost": 10, "desc": "강력한 일격 (30 대미지)"},
    "방어 태세": {"damage": 0,  "mp_cost": 8,  "desc": "다음 공격 피해 50% 감소", "effect": "defend"},
    "파이어볼": {"damage": 45, "mp_cost": 20, "desc": "불덩이 발사 (45 대미지)"},
    "마나 폭발": {"damage": 60, "mp_cost": 35, "desc": "전력 마나 방출 (60 대미지)"},
    "급소 찌르기": {"damage": 50, "mp_cost": 15, "desc": "급소 공격 (50 대미지, 치명타 확률↑)"},
    "연막탄":   {"damage": 0,  "mp_cost": 10, "desc": "적 명중률 -30%", "effect": "blind"},
}

MONSTERS = [
    {"name": "슬라임",     "hp": 30,  "atk": 6,  "defense": 1, "exp": 15, "gold": 10},
    {"name": "고블린",     "hp": 50,  "atk": 10, "defense": 3, "exp": 25, "gold": 20},
    {"name": "오크",       "hp": 80,  "atk": 15, "defense": 5, "exp": 40, "gold": 35},
    {"name": "다크 엘프",  "hp": 100, "atk": 20, "defense": 7, "exp": 60, "gold": 50},
    {"name": "드래곤",     "hp": 200, "atk": 35, "defense": 12,"exp": 150,"gold": 200},
]

ITEMS = {
    "체력 포션":   {"price": 30,  "effect": "heal",   "value": 40, "desc": "HP 40 회복"},
    "마나 포션":   {"price": 25,  "effect": "mp",     "value": 30, "desc": "MP 30 회복"},
    "강화 포션":   {"price": 80,  "effect": "atk_up", "value": 5,  "desc": "공격력 +5 (전투 중)"},
    "철제 갑옷":   {"price": 120, "effect": "def_up", "value": 5,  "desc": "방어력 +5 (영구)"},
}

# ── 플레이어 ──────────────────────────────────────────────────────────────────
class Player:
    def __init__(self, name, cls):
        stats = CLASSES[cls]
        self.name     = name
        self.cls      = cls
        self.hp       = stats["hp"]
        self.max_hp   = stats["hp"]
        self.mp       = stats["mp"]
        self.max_mp   = stats["mp"]
        self.atk      = stats["atk"]
        self.defense  = stats["defense"]
        self.skills   = stats["skills"]
        self.exp      = 0
        self.level    = 1
        self.gold     = 50
        self.inventory= []
        self.defending= False

    def is_alive(self):
        return self.hp > 0

    def exp_to_next(self):
        return self.level * 50

    def gain_exp(self, amount):
        self.exp += amount
        p(f"  경험치 +{amount} ({self.exp}/{self.exp_to_next()})", C.CYAN)
        while self.exp >= self.exp_to_next():
            self.exp -= self.exp_to_next()
            self.level_up()

    def level_up(self):
        self.level += 1
        self.max_hp += 15
        self.hp = self.max_hp
        self.max_mp += 10
        self.mp = self.max_mp
        self.atk += 3
        self.defense += 1
        slow(f"\n★ 레벨 업! → Lv.{self.level} ★", C.YELLOW)
        p(f"  HP+15 / MP+10 / ATK+3 / DEF+1", C.GREEN)

    def show_status(self):
        hr()
        p(f" {self.name} [{self.cls}] Lv.{self.level}", C.BOLD + C.CYAN)
        hp_bar = bar(self.hp, self.max_hp, C.RED)
        mp_bar = bar(self.mp, self.max_mp, C.BLUE)
        print(f"  HP {hp_bar} {self.hp}/{self.max_hp}")
        print(f"  MP {mp_bar} {self.mp}/{self.max_mp}")
        p(f"  ATK:{self.atk}  DEF:{self.defense}  Gold:{self.gold}G", C.YELLOW)
        hr()

# ── 유틸 ──────────────────────────────────────────────────────────────────────
def bar(cur, max_, color, length=20):
    filled = int(cur / max_ * length)
    return f"{color}{'█' * filled}{'░' * (length - filled)}{C.RESET}"

def choose(prompt, options):
    """번호 선택 인터페이스"""
    p(prompt, C.CYAN)
    for i, opt in enumerate(options, 1):
        p(f"  [{i}] {opt}", C.WHITE)
    while True:
        try:
            ans = input(f"{C.YELLOW}> {C.RESET}").strip()
            idx = int(ans) - 1
            if 0 <= idx < len(options):
                return idx
            p("번호를 다시 확인해주세요.", C.RED)
        except (ValueError, EOFError):
            p("번호를 입력해주세요.", C.RED)

# ── 전투 ──────────────────────────────────────────────────────────────────────
def battle(player, monster_data):
    m = monster_data.copy()
    m_name = m["name"]
    m_hp   = m["hp"]
    blinded = False   # 몬스터 상태

    slow(f"\n⚔  {m_name} 이(가) 나타났다!", C.RED)
    p(f"   HP:{m_hp}  ATK:{m['atk']}  DEF:{m['defense']}", C.WHITE)

    player.defending = False

    while player.is_alive() and m_hp > 0:
        hr()
        hp_bar = bar(player.hp, player.max_hp, C.GREEN)
        em_bar = bar(m_hp, m["hp"], C.RED)
        print(f"  나  {hp_bar} {player.hp}/{player.max_hp}")
        print(f"  {m_name}  {em_bar} {m_hp}/{m['hp']}")
        hr()

        # 플레이어 턴
        action = choose("행동 선택:", ["공격", "스킬", "아이템", "도망"])
        player.defending = False

        if action == 0:  # 공격
            dmg = max(1, player.atk - m["defense"] + random.randint(-3, 5))
            m_hp -= dmg
            p(f"  → {m_name}에게 {dmg} 대미지!", C.GREEN)

        elif action == 1:  # 스킬
            skill_names = player.skills
            skill_opts  = [f"{s} — {SKILLS[s]['desc']} (MP:{SKILLS[s]['mp_cost']})" for s in skill_names]
            skill_opts.append("← 취소")
            si = choose("스킬 선택:", skill_opts)
            if si == len(skill_names):
                continue
            sk_name = skill_names[si]
            sk = SKILLS[sk_name]
            if player.mp < sk["mp_cost"]:
                p("  MP가 부족합니다!", C.RED)
                continue
            player.mp -= sk["mp_cost"]
            eff = sk.get("effect")
            if eff == "defend":
                player.defending = True
                p("  방어 태세를 취했다.", C.CYAN)
            elif eff == "blind":
                blinded = True
                p(f"  {m_name}의 시야가 흐려졌다!", C.CYAN)
            else:
                # 도적 급소: 치명타
                crit = 1
                if sk_name == "급소 찌르기" and random.random() < 0.4:
                    crit = 2
                    p("  ★ 치명타!", C.YELLOW)
                dmg = max(1, sk["damage"] * crit - m["defense"])
                m_hp -= dmg
                p(f"  [{sk_name}] → {dmg} 대미지!", C.GREEN)

        elif action == 2:  # 아이템
            usable = [i for i in player.inventory if i in ITEMS]
            if not usable:
                p("  사용할 아이템이 없습니다.", C.RED)
                continue
            item_idx = choose("아이템 사용:", usable + ["← 취소"])
            if item_idx == len(usable):
                continue
            item_name = usable[item_idx]
            it = ITEMS[item_name]
            player.inventory.remove(item_name)
            if it["effect"] == "heal":
                player.hp = min(player.max_hp, player.hp + it["value"])
                p(f"  HP +{it['value']} 회복!", C.GREEN)
            elif it["effect"] == "mp":
                player.mp = min(player.max_mp, player.mp + it["value"])
                p(f"  MP +{it['value']} 회복!", C.BLUE)
            elif it["effect"] == "atk_up":
                player.atk += it["value"]
                p(f"  공격력 +{it['value']}!", C.YELLOW)

        elif action == 3:  # 도망
            if random.random() < 0.5:
                p("  도망쳤다!", C.CYAN)
                return False
            else:
                p("  도망에 실패했다!", C.RED)

        if m_hp <= 0:
            break

        # 몬스터 턴
        if blinded and random.random() < 0.3:
            p(f"  {m_name}의 공격이 빗나갔다!", C.CYAN)
            blinded = False
        else:
            m_dmg = max(1, m["atk"] - player.defense + random.randint(-2, 4))
            if player.defending:
                m_dmg = m_dmg // 2
                p(f"  {m_name}의 공격! 방어로 {m_dmg} 대미지 감소!", C.YELLOW)
            else:
                p(f"  {m_name}의 공격! {m_dmg} 대미지!", C.RED)
            player.hp -= m_dmg

    if player.is_alive():
        slow(f"\n✓ {m_name} 처치!", C.GREEN)
        player.gold += m["gold"]
        p(f"  Gold +{m['gold']}G", C.YELLOW)
        player.gain_exp(m["exp"])
        return True
    else:
        slow("\n✗ 당신은 쓰러졌습니다...", C.RED)
        return None  # 사망

# ── 상점 ──────────────────────────────────────────────────────────────────────
def shop(player):
    slow("\n🏪 상점에 오신 것을 환영합니다!", C.YELLOW)
    while True:
        p(f"  소지금: {player.gold}G", C.YELLOW)
        opts = [f"{name} — {data['desc']} ({data['price']}G)" for name, data in ITEMS.items()]
        opts.append("← 나가기")
        idx = choose("구매할 아이템:", opts)
        if idx == len(ITEMS):
            break
        item_name = list(ITEMS.keys())[idx]
        item_data  = ITEMS[item_name]
        if player.gold < item_data["price"]:
            p("  골드가 부족합니다.", C.RED)
        else:
            player.gold -= item_data["price"]
            if item_data["effect"] == "def_up":
                player.defense += item_data["value"]
                p(f"  방어력이 영구적으로 +{item_data['value']} 증가!", C.GREEN)
            else:
                player.inventory.append(item_name)
                p(f"  {item_name} 구입 완료!", C.GREEN)

# ── 마을 메뉴 ─────────────────────────────────────────────────────────────────
def town(player):
    while True:
        slow("\n🏘  마을", C.CYAN)
        action = choose("어디로 갈까?", ["모험 떠나기", "상점", "상태 확인", "게임 종료"])
        if action == 0:
            return "adventure"
        elif action == 1:
            shop(player)
        elif action == 2:
            player.show_status()
            inv_str = ", ".join(player.inventory) if player.inventory else "없음"
            p(f"  인벤토리: {inv_str}", C.WHITE)
        elif action == 3:
            slow("\n게임을 종료합니다. 수고하셨습니다!", C.CYAN)
            sys.exit(0)

# ── 메인 ──────────────────────────────────────────────────────────────────────
def main():
    slow("\n" + "═" * 50, C.BLUE)
    slow("     ⚔  텍스트 RPG: 어둠의 던전  ⚔", C.BOLD + C.YELLOW)
    slow("═" * 50, C.BLUE)

    name = input(f"\n{C.CYAN}캐릭터 이름을 입력하세요: {C.RESET}").strip() or "용사"

    cls_idx = choose("직업 선택:", list(CLASSES.keys()))
    cls = list(CLASSES.keys())[cls_idx]
    player = Player(name, cls)

    slow(f"\n{name} ({cls})의 모험이 시작됩니다!", C.GREEN)
    player.show_status()

    dungeon_floor = 0
    wins = 0

    while True:
        result = town(player)

        if result == "adventure":
            # 층마다 점점 강한 몬스터
            floor_monsters = MONSTERS[:min(dungeon_floor + 2, len(MONSTERS))]
            monster = random.choice(floor_monsters)

            outcome = battle(player, monster)

            if outcome is None:  # 사망
                slow("\nGAME OVER", C.RED)
                p(f"최종 레벨: {player.level} / 처치 수: {wins}", C.WHITE)
                break
            elif outcome:        # 승리
                wins += 1
                if wins % 3 == 0:
                    dungeon_floor = min(dungeon_floor + 1, len(MONSTERS) - 1)
                    slow(f"\n던전 {dungeon_floor + 1}층으로 진입!", C.YELLOW)
            # 도망 → 마을로

if __name__ == "__main__":
    main()
