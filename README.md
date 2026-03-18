# Chat Games

텍스트 기반 게임 모음입니다.

## 게임 목록

### text_rpg
터미널에서 즐기는 텍스트 RPG.

- 직업 선택: 전사 / 마법사 / 도적
- 몬스터 전투, 스킬 시스템, 레벨업
- 상점에서 아이템 구매
- 던전 층마다 강해지는 몬스터

**실행 방법:**
```bash
# 클래식 텍스트 RPG (번호 선택 방식)
python3 text_rpg/game.py

# Claude GM 채팅 RPG (자연어 대화 방식)
export ANTHROPIC_API_KEY='your-api-key'
python3 text_rpg/chat_rpg.py
```
