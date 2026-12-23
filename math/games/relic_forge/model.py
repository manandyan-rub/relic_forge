"""Server-only Last Petal model. Amounts are integer hundredths of total bet.
Natural sampling and weighted export are different distributions: only exported
lookup weights define measured development RTP. No browser outcome generation.
"""
import json
import random
from copy import deepcopy
from pathlib import Path

RULES = json.loads(Path(__file__).with_name('rules.json').read_text())
SYMBOLS = list(RULES['paytable'])
MODES = tuple(RULES['modes'])
BONUS_RULES = json.loads(Path(__file__).with_name('bonus_rules.json').read_text())
BONUS_MODES = tuple(BONUS_RULES)
ALL_MODES = MODES + BONUS_MODES
CAP = RULES['cap']
REELS = [[SYMBOLS[(i * 3 + r * 5 + i // 8) % 8] for i in range(97)] for r in range(5)]

def attach_purchase_cost(book,cost):
    """Bind the exported purchase price to its book for immutable recovery receipts.
    Payout amounts always remain in original base-bet units.
    """
    if book['events'][0]['type']=='bonusStart':
        if not isinstance(cost,int) or cost<=0: raise ValueError('Invalid purchase price')
        book['events'][0]['purchaseCostMultiplier']=cost
    return book

def partner(reel):
    """A Wild expands across its own reel and the next one (the last reel takes the one before)."""
    return reel + 1 if reel < 4 else reel - 1

def cover(reel, taken):
    """Reels a new Wild on `reel` fills: two reels, or only its own when the partner is already Wild."""
    other = partner(reel)
    return [reel] if other in taken else sorted((reel, other))

def evaluate(board, expanded, budget=CAP, links=None):
    """Best LTR match/line; all-Wild pays keeper. `expanded` maps every Wild reel to its
    multiplier and `links` maps it to the anchor reel of its (double) Wild. A line adds each
    participating Wild's multiplier once, however many of its reels it crosses (identity 1).
    Cap credits lines in ascending line order.
    """
    links = links or {}
    wins = []
    for index, line in enumerate(RULES['lines'], 1):
        cells = [board[r][line[r]] for r in range(5)]
        best = None
        for symbol, pays in RULES['paytable'].items():
            count = 0
            for cell in cells:
                if cell not in (symbol, 'wild'):
                    break
                count += 1
            if count < 3:
                continue
            anchors = {links.get(r, r) for r in range(count) if cells[r] == 'wild' and r in expanded}
            mult = max(1, sum(expanded[a] for a in anchors))
            base = pays[count - 3]
            value = base * mult
            if best is None or value > best['uncappedWin']:
                best = dict(symbol=symbol, kind=count, win=value, uncappedWin=value,
                    positions=[dict(reel=r, row=line[r]) for r in range(count)],
                    meta=dict(lineIndex=index, winWithoutMult=base, lineMultiplier=mult))
        if best is not None and budget > 0:
            best['win'] = min(best['win'], budget)
            budget -= best['win']
            wins.append(best)
    return sum(w['win'] for w in wins), wins

def generate(mode, seed, scenario=None):
    if mode not in ALL_MODES:
        raise ValueError('Unsupported Last Petal mode')
    rng = random.Random(seed)
    purchase = BONUS_RULES.get(mode)
    world = purchase['world'] if purchase else mode
    settings = dict(RULES['modes'][world])
    if purchase:
        settings.update(freeWildChance=purchase['freeWildChance'],multipliers=purchase['multipliers'])
    spin = 0
    events, sticky, sticky_links = [], {}, {}
    total = base_win = feature_win = 0
    def emit(kind, **data):
        events.append(dict(index=len(events), type=kind, **data))
    def reveal(free=False, force=None):
        nonlocal total, base_win, feature_win
        board = []
        scatter_reels = []
        for strip in REELS:
            stop = rng.randrange(len(strip))
            board.append([strip[(stop + row) % len(strip)] for row in range(5)])
        expanding = dict(sticky) if free else {}
        links = dict(sticky_links) if free else {}
        new = []
        def add(reel, multiplier, row):
            reels = cover(reel, expanding)
            for r in reels:
                expanding[r] = multiplier
                links[r] = reel
            new.append(dict(reel=reel, row=row, multiplier=multiplier, reels=reels))
        def drop(group):
            for r in group['reels']:
                expanding.pop(r, None)
                links.pop(r, None)
            new.remove(group)
        chance = settings['freeWildChance' if free else 'baseWildChance']
        for reel in range(5):
            if reel not in expanding and rng.random() < chance:
                add(reel, rng.choice(settings['multipliers']), rng.randrange(5))
        if purchase and free and spin==1 and purchase['startingWildReels']:
            # Pick the guaranteed reel and enhanced value on the server before reveal.
            reel = rng.randrange(5)
            multiplier = rng.choice([m for m in settings['multipliers'] if m>=purchase['minimumStartingMultiplier']])
            # The guaranteed Wild is placed first; the other new Wilds are then re-placed in reel
            # order, so every Wild's cover follows the same rule the client checks in event order.
            others = [(w['reel'], w['multiplier'], w['row']) for w in new]
            for group in list(new):
                drop(group)
            add(reel, multiplier, rng.randrange(5))
            for other, m, row in others:
                if other not in expanding:
                    add(other, m, row)
        if force in ('expanding','multiple','cap'):
            expanding, links, new = {}, {}, []
            seeds = [(1,2)] if force == 'expanding' else [(1,2),(3,3)] if force == 'multiple' else [(r,max(settings['multipliers'])) for r in (0,2,4)]
            for reel, multiplier in seeds:
                add(reel, multiplier, 2)
            for r in range(5):
                board[r][2] = 'keeper'
        if force == 'small':
            expanding, links, new = {}, {}, []
            for r in range(3):
                board[r][0] = 'flower'
        if force == 'lines':
            expanding, links, new = {}, {}, []
            board = [['guardian'] * 5 for _ in range(5)]
        if force == 'loss':
            expanding, links, new = {}, {}, []
            # Keep showcase losses on natural reel strips, with mixed symbols.
            # This forced scenario never changes ordinary outcome sampling.
            for attempt in range(1001):
                if all(len(set(column)) >= 3 for column in board) and evaluate(board, {})[0] == 0:
                    break
                if attempt == 1000:
                    raise RuntimeError('Unable to generate a mixed showcase loss')
                board = []
                for strip in REELS:
                    stop = rng.randrange(len(strip))
                    board.append([strip[(stop + row) % len(strip)] for row in range(5)])
        # Sticky reels show fully Wild; each new Wild shows only its seed before expanding.
        for reel in expanding:
            if free and reel in sticky:
                board[reel] = ['wild'] * 5
        for w in new:
            board[w['reel']][w['row']] = 'wild'
        if force == 'bonus':
            expanding, links, new = {}, {}, []
            # Remove seed Wilds to avoid an unexpanded special on trigger boards.
            board = [[s if s != 'wild' else 'flower' for s in col] for col in board]
            # Three different reels and any row, drawn from this book's own seed.
            scatter_reels = sorted(rng.sample(range(5), 3))
            for r in scatter_reels:
                board[r][rng.randrange(5)] = 'scatter'
        emit('reveal', board=deepcopy(board), gameType='freegame' if free else 'basegame',
             world=world, mode=mode, contract=RULES['version'], anticipation=[int(len([s for s in scatter_reels if s < r]) >= 2) for r in range(5)])
        if new:
            emit('expandWilds', wilds=new, sticky=free)
        for reel in expanding:
            board[reel] = ['wild'] * 5
        if free:
            sticky.update(expanding)
            sticky_links.update(links)
            anchors = sorted(set(sticky_links.values()))
            emit('stickyWildState', wilds=[dict(reel=a, multiplier=sticky[a], reels=sorted(r for r, x in sticky_links.items() if x == a)) for a in anchors])
        value, wins = evaluate(board, expanding, CAP-total, links)
        emit('winInfo', totalWin=value, wins=wins)
        total += value
        if free:
            feature_win += value
        else:
            base_win += value
        emit('setWin', amount=value)
        emit('setTotalWin', amount=total)
    bonus = bool(purchase) or scenario in ('bonus','cap') or (scenario is None and rng.random() < settings['bonusProbability'])
    if purchase:
        emit('bonusStart',contract=RULES['version'],world=world,mode=mode,variant=purchase['variant'],totalFs=10)
    else:
        reveal(force='bonus' if bonus else scenario)
    if bonus and total < CAP:
        if not purchase:
            emit('freeSpinTrigger', totalFs=10)
        for spin in range(1,11):
            if total >= CAP:
                break
            emit('updateFreeSpin', amount=spin,total=10)
            reveal(free=True, force='cap' if scenario=='cap' and spin==1 else None)
        emit('freeSpinEnd', amount=feature_win)
    if total == CAP:
        emit('wincap', amount=CAP)
    emit('finalWin', amount=total)
    return dict(id=seed,payoutMultiplier=total,events=events,
        criteria='feature' if bonus else 'base',baseGameWins=base_win/100,freeGameWins=feature_win/100)
