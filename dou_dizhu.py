import random
from collections import Counter
from dataclasses import dataclass
from typing import List, Optional, Tuple

# Ranks ordered from low to high for Dou Dizhu.
RANK_ORDER = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2", "BJ", "RJ"]
RANK_VALUE = {rank: i for i, rank in enumerate(RANK_ORDER)}


@dataclass(frozen=True)
class Combo:
    kind: str
    rank: int
    size: int


class Player:
    def __init__(self, name: str) -> None:
        self.name = name
        self.hand: List[str] = []
        self.is_landlord = False

    def sort_hand(self) -> None:
        self.hand.sort(key=lambda card: RANK_VALUE[card])


def build_deck() -> List[str]:
    deck = []
    for rank in RANK_ORDER[:-2]:
        deck.extend([rank] * 4)
    deck.extend(["BJ", "RJ"])
    return deck


def deal_cards(players: List[Player]) -> List[str]:
    deck = build_deck()
    random.shuffle(deck)
    for i in range(17):
        for player in players:
            player.hand.append(deck.pop())
    base = deck  # remaining 3 cards
    for player in players:
        player.sort_hand()
    return base


def evaluate_strength(hand: List[str]) -> int:
    counts = Counter(hand)
    high_cards = sum(counts[rank] for rank in ["2", "BJ", "RJ"])
    bombs = sum(1 for count in counts.values() if count >= 4)
    total_value = sum(RANK_VALUE[card] for card in hand)
    return high_cards * 5 + bombs * 20 + total_value


def bidding_round(players: List[Player]) -> Player:
    base_bids: List[Tuple[Player, int]] = []
    for player in players:
        if player.name == "You":
            while True:
                try:
                    bid_input = input("请输入叫地主分数(0-3，0表示不叫)：").strip()
                    bid = int(bid_input)
                    if 0 <= bid <= 3:
                        break
                except ValueError:
                    pass
                print("输入无效，请输入0到3之间的整数。")
        else:
            strength = evaluate_strength(player.hand)
            if strength > 250:
                bid = 3
            elif strength > 220:
                bid = 2
            elif strength > 190:
                bid = 1
            else:
                bid = 0
            print(f"{player.name} 叫分：{bid}")
        base_bids.append((player, bid))

    winning_bid = -1
    landlord: Optional[Player] = None
    for player, bid in base_bids:
        if bid > winning_bid:
            winning_bid = bid
            landlord = player
    if landlord is None or winning_bid == 0:
        landlord = random.choice(players)
        print("无人叫分，随机指定地主。")
    landlord.is_landlord = True
    print(f"地主是：{landlord.name} (叫分 {winning_bid})")
    return landlord


def display_hand(player: Player) -> None:
    counts = Counter(player.hand)
    parts = [f"{rank}x{counts[rank]}" for rank in RANK_ORDER if rank in counts]
    print(f"{player.name} 手牌：{' '.join(parts)}")


def parse_cards_from_input(raw: str, hand: List[str]) -> Optional[List[str]]:
    tokens = [tok.strip().upper().replace("B", "B").replace("R", "R") for tok in raw.split() if tok.strip()]
    if not tokens:
        return None
    hand_counts = Counter(card.upper() if len(card) <= 2 else card for card in hand)
    selected = Counter(tokens)
    for card, count in selected.items():
        if hand_counts[card] < count:
            return None
    return list(tokens)


def identify_combo(cards: List[str]) -> Optional[Combo]:
    if not cards:
        return None
    cards = [card.upper() for card in cards]
    counts = Counter(cards)
    if len(cards) == 1:
        rank_value = RANK_VALUE[cards[0]]
        return Combo("single", rank_value, 1)
    if len(cards) == 2 and set(cards) == {"BJ", "RJ"}:
        return Combo("rocket", max(RANK_VALUE[cards[0]], RANK_VALUE[cards[1]]), 2)
    if len(counts) == 1:
        count = next(iter(counts.values()))
        rank_value = RANK_VALUE[next(iter(counts.keys()))]
        if count == 2:
            return Combo("pair", rank_value, 2)
        if count == 3:
            return Combo("triple", rank_value, 3)
        if count == 4:
            return Combo("bomb", rank_value, 4)
    return None


def combo_beats(new_combo: Combo, last_combo: Combo) -> bool:
    if new_combo.kind == "rocket":
        return True
    if last_combo.kind == "rocket":
        return False
    if new_combo.kind == "bomb" and last_combo.kind != "bomb":
        return True
    if new_combo.kind != last_combo.kind:
        return False
    if new_combo.kind == "bomb" and last_combo.kind == "bomb":
        return new_combo.rank > last_combo.rank
    if new_combo.size != last_combo.size:
        return False
    return new_combo.rank > last_combo.rank


def remove_cards(hand: List[str], cards: List[str]) -> None:
    for card in cards:
        hand.remove(card)


def list_available_combos(hand: List[str]) -> List[Tuple[List[str], Combo]]:
    combos: List[Tuple[List[str], Combo]] = []
    counts = Counter(hand)
    for rank, count in counts.items():
        if count >= 1:
            combos.append(([rank], Combo("single", RANK_VALUE[rank], 1)))
        if count >= 2:
            combos.append(([rank, rank], Combo("pair", RANK_VALUE[rank], 2)))
        if count >= 3:
            combos.append(([rank, rank, rank], Combo("triple", RANK_VALUE[rank], 3)))
        if count >= 4:
            combos.append(([rank] * 4, Combo("bomb", RANK_VALUE[rank], 4)))
    if counts["BJ"] and counts["RJ"]:
        combos.append((["BJ", "RJ"], Combo("rocket", RANK_VALUE["RJ"], 2)))
    combos.sort(key=lambda item: (item[1].rank, item[1].size))
    return combos


def combos_that_beat(hand: List[str], last_combo: Combo) -> List[Tuple[List[str], Combo]]:
    winners = []
    for cards, combo in list_available_combos(hand):
        if combo_beats(combo, last_combo):
            winners.append((cards, combo))
    winners.sort(key=lambda item: (item[1].rank, item[1].size))
    return winners


def ai_choose_move(player: Player, last_combo: Optional[Combo]) -> Tuple[Optional[List[str]], Optional[Combo]]:
    if last_combo is None:
        return list_available_combos(player.hand)[0]
    candidates = combos_that_beat(player.hand, last_combo)
    if not candidates:
        return None, None
    return candidates[0]


def play_turn(player: Player, last_combo: Optional[Combo]) -> Tuple[Optional[List[str]], Optional[Combo]]:
    print("-" * 40)
    print(f"轮到 {player.name} 出牌")
    if player.name == "You":
        display_hand(player)
        if last_combo:
            print(f"当前需要大过的牌型：{last_combo.kind} (起始牌 {RANK_ORDER[last_combo.rank]})")
        while True:
            move = input("请输入要出的牌，用空格分隔（输入pass跳过）：").strip()
            if move.lower() == "pass":
                return None, None
            selected = parse_cards_from_input(move, player.hand)
            if selected is None:
                print("选牌无效，请检查格式和手牌。")
                continue
            combo = identify_combo(selected)
            if combo is None:
                print("不支持的牌型，请重新选择。当前版本支持：单张、对子、三张、炸弹、王炸。")
                continue
            if last_combo and not combo_beats(combo, last_combo):
                print("这手牌无法大过上一手，请重新选择或pass。")
                continue
            return selected, combo
    else:
        cards, combo = ai_choose_move(player, last_combo)
        if cards is None:
            print(f"{player.name} 选择：pass")
            return None, None
        print(f"{player.name} 出牌：{' '.join(cards)} ({combo.kind})")
        return cards, combo


def game_loop(players: List[Player], landlord: Player, base_cards: List[str]) -> None:
    landlord.hand.extend(base_cards)
    landlord.sort_hand()
    print(f"底牌：{' '.join(base_cards)} 已加入 {landlord.name} 的手牌")
    current_index = players.index(landlord)
    last_combo: Optional[Combo] = None
    passes = 0

    while True:
        player = players[current_index]
        cards, combo = play_turn(player, last_combo)
        if cards and combo:
            remove_cards(player.hand, cards)
            last_combo = combo
            passes = 0
            if not player.hand:
                role = "地主" if player.is_landlord else "农民"
                print(f"{player.name} ({role}) 已出完所有牌，游戏结束！")
                break
        else:
            passes += 1
            if passes >= 2:
                print("两家连续pass，轮次重置。")
                last_combo = None
                passes = 0
        current_index = (current_index + 1) % len(players)


def main() -> None:
    print("欢迎来到简易欢乐斗地主！\n规则简化：仅支持单张、对子、三张、炸弹、王炸，不含顺子和带牌玩法。")
    players = [Player("You"), Player("机器人A"), Player("机器人B")]
    base_cards = deal_cards(players)
    landlord = bidding_round(players)
    game_loop(players, landlord, base_cards)


if __name__ == "__main__":
    main()
