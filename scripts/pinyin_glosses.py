"""Make Chinese pinyin tap-to-translate.

For every Chinese phrase in public/content/zh.json (island sentences, dialogue
lines, narration paragraphs and vocabulary) this writes `segments`: a list of
plain strings (spaces, punctuation) and [pinyin, hanzi] word pairs. English
meanings live once per word in the pack's `glossary`, keyed "hanzi|pinyin"
(pinyin lower-cased), so the app can show a meaning for any word you click.

Usage:
  python scripts/pinyin_glosses.py /path/to/cedict_ts.u8

Meanings come from CC-CEDICT (https://www.mdbg.net/chinese/dictionary?page=cedict,
CC BY-SA 4.0), corrected by GRAMMAR below and scripts/zh-glossary-overrides.json.
Needs: pip install pypinyin jieba
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pinyin_add as P  # noqa: E402
from pypinyin.contrib.tone_convert import to_tone  # noqa: E402

CONTENT_DIR = Path(__file__).resolve().parents[1] / 'public/content'

# Grammar words whose dictionary entry is unhelpful in context: (hanzi, pinyin) -> gloss
GRAMMAR = {
    ('了', 'le'): '(particle: completed action / new situation)',
    ('的', 'de'): "(particle: 's, of; links description to noun)",
    ('得', 'de'): '(particle: links a verb to how it is done)',
    ('得', 'děi'): 'must; have to',
    ('地', 'de'): '(particle: turns a word into an adverb, -ly)',
    ('着', 'zhe'): '(particle: ongoing action, -ing)',
    ('过', 'guo'): '(particle: have done before)',
    ('吗', 'ma'): '(question particle: turns a statement into a yes/no question)',
    ('吧', 'ba'): "(particle: suggestion, let's …)",
    ('呢', 'ne'): '(particle: and …? / what about …?)',
    ('个', 'gè'): '(general measure word for things and people)',
    ('在', 'zài'): 'at; in; (before a verb: in the middle of doing)',
    ('是', 'shì'): 'to be (is / am / are)',
    ('是的', 'shì de'): 'yes; that is right',
    ('不', 'bù'): 'not; no',
    ('不', 'bú'): 'not; no',
    ('不', 'bu'): '(not; in "can\'t manage to …")',
    ('没', 'méi'): 'not (did not / do not have)',
    ('很', 'hěn'): 'very (often just links a subject to an adjective)',
    ('太', 'tài'): 'too; extremely',
    ('一', 'yí'): 'one; a',
    ('一', 'yì'): 'one; a',
    ('一', 'yī'): 'one',
    ('请', 'qǐng'): 'please',
    ('把', 'bǎ'): '(marks the object before the verb)',
    ('要', 'yào'): 'to want; will',
    ('会', 'huì'): 'can; will; to know how to',
    ('和', 'hé'): 'and; with',
    ('这', 'zhè'): 'this',
    ('那', 'nà'): 'that',
    ('这个', 'zhège'): 'this; this one',
    ('那个', 'nàge'): 'that; that one',
    ('我', 'wǒ'): 'I; me',
    ('你', 'nǐ'): 'you',
    ('他', 'tā'): 'he; him',
    ('她', 'tā'): 'she; her',
    ('它', 'tā'): 'it',
    ('我们', 'wǒmen'): 'we; us',
    ('更', 'gèng'): 'more; even more',
    ('再', 'zài'): 'again',
    ('向', 'xiàng'): 'towards',
    ('从', 'cóng'): 'from',
    ('有', 'yǒu'): 'to have; there is',
    ('累', 'lèi'): 'tired',
    ('好', 'hǎo'): 'good; well',
    ('早', 'zǎo'): 'early',
    ('晚', 'wǎn'): 'late',
    ('多', 'duō'): 'many; much; a lot',
    ('少', 'shǎo'): 'few; little; less',
    ('点', 'diǎn'): 'a bit',
    ('次', 'cì'): 'time (occurrence)',
    ('久', 'jiǔ'): 'long (time)',
    ('慢', 'màn'): 'slow; slowly',
    ('快', 'kuài'): 'fast; quickly',
    ('转', 'zhuǎn'): 'to turn',
    ('左转', 'zuǒzhuǎn'): 'turn left',
    ('右转', 'yòuzhuǎn'): 'turn right',
    ('糟', 'zāo'): 'bad; terrible',
    ('准备', 'zhǔnbèi'): 'to prepare; to get ready',
    ('不要', 'búyào'): "don't want; don't",
    ('等会儿', 'děnghuìr'): 'in a while; later',
    ('喝水', 'hēshuǐ'): 'to drink water',
    ('热', 'rè'): 'hot',
    ('感觉', 'gǎnjué'): 'to feel; feeling',
    ('差', 'chà'): 'bad; poor',
    ('帮帮', 'bāngbang'): 'to help (out)',
    ('非常感谢', 'fēicháng gǎnxiè'): 'thank you very much',
    ('不是', 'búshì'): 'is not; am not; are not',
    ('地方', 'dìfāng'): 'place',
    ('来自', 'láizì'): 'to come from',
    ('谁', 'shuí'): 'who',
    ('里面', 'lǐmiàn'): 'inside',
    ('起', 'qǐ'): 'to get up',
    ('不好', 'bùhǎo'): 'not good; badly',
    ('大家', 'dàjiā'): 'everyone',
    ('不到', 'budào'): "can't (manage to)",
    ('待', 'dài'): 'to stay',
    ('不会', 'búhuì'): "won't; can't",
    ('等', 'děng'): 'to wait (for)',
    ('不了', 'buliǎo'): 'unable to',
    ('天', 'tiān'): 'day',
    ('读', 'dú'): 'to read',
    ('书', 'shū'): 'book',
    ('不用', 'búyòng'): "don't use; no need to",
    ('茶', 'chá'): 'tea',
    ('糖', 'táng'): 'sugar',
    ('吃', 'chī'): 'to eat',
    ('好多', 'hǎoduō'): 'much (better); a lot',
    ('病', 'bìng'): 'sick; ill',
    ('话', 'huà'): 'words; talk',
    ('提问', 'tíwèn'): 'to ask a question',
    ('知道', 'zhīdào'): 'to know',
    ('试', 'shì'): 'to try',
    ('待在家里', 'dàizài jiālǐ'): 'to stay at home',
    ('路', 'lù'): 'road; way',
    ('站', 'zhàn'): 'to stand',
    ('直', 'zhí'): 'straight',
    ('合住', 'hézhù'): 'to live together; to share a home',
    ('贵', 'guì'): 'expensive',
    ('难', 'nán'): 'hard; difficult',
    ('新', 'xīn'): 'new',
    ('旧', 'jiù'): 'old (not new)',
    ('两', 'liǎng'): 'two',
    ('时间', 'shíjiān'): 'time',
    ('住', 'zhù'): 'to live; to stay',
    ('检查', 'jiǎnchá'): 'to check; to inspect',
    ('休息', 'xiūxī'): 'to rest',
    ('吃饭', 'chīfàn'): 'to eat (a meal)',
    ('交谈', 'jiāotán'): 'to talk; to chat',
    ('下来', 'xiàlái'): 'down (as in "write down")',
    ('关上', 'guānshàng'): 'to close',
    ('生活', 'shēnghuó'): 'life',
    ('小', 'xiǎo'): 'small',
    ('大', 'dà'): 'big',
    ('会议', 'huìyì'): 'meeting',
    ('没有', 'méiyǒu'): "don't have; there isn't",
    ('工作', 'gōngzuò'): 'to work; job',
    ('需要', 'xūyào'): 'to need',
    ('帮助', 'bāngzhù'): 'help; to help',
    ('今天', 'jīntiān'): 'today',
    ('一起', 'yìqǐ'): 'together',
    ('什么', 'shénme'): 'what',
    ('哪里', 'nǎlǐ'): 'where',
    ('外面', 'wàimiàn'): 'outside',
    ('看', 'kàn'): 'to look at; to watch; to read',
    ('去', 'qù'): 'to go',
    ('走', 'zǒu'): 'to walk; to go; to leave',
    ('移动', 'yídòng'): 'to move',
    ('坐', 'zuò'): 'to sit',
    ('打开', 'dǎkāi'): 'to open',
    ('附近', 'fùjìn'): 'nearby',
    ('远', 'yuǎn'): 'far',
    ('改变', 'gǎibiàn'): 'to change; a change',
    ('重要', 'zhòngyào'): 'important',
    ('便宜', 'piányi'): 'cheap',
    ('容易', 'róngyì'): 'easy',
    ('足够', 'zúgòu'): 'enough',
    ('选择', 'xuǎnzé'): 'choice; option; to choose',
    ('问题', 'wèntí'): 'question; problem',
    ('咖啡', 'kāfēi'): 'coffee',
    ('喝酒', 'hējiǔ'): 'to drink (alcohol)',
    ('忙', 'máng'): 'busy',
    ('说', 'shuō'): 'to speak; to say',
    ('听', 'tīng'): 'to listen; to hear',
    ('回答', 'huídá'): 'to answer',
    ('早餐', 'zǎocān'): 'breakfast',
    ('午餐', 'wǔcān'): 'lunch',
    ('晚餐', 'wǎncān'): 'dinner',
    ('上班', 'shàngbān'): 'to go to work; to be at work',
    ('经常', 'jīngcháng'): 'often',
    ('马上', 'mǎshàng'): 'right away; soon',
    ('开始', 'kāishǐ'): 'to start',
    ('停止', 'tíngzhǐ'): 'to stop',
    ('结束', 'jiéshù'): 'to finish; to end',
    ('完成', 'wánchéng'): 'to finish; to complete',
    ('继续', 'jìxù'): 'to continue',
    ('努力', 'nǔlì'): 'to try hard',
    ('不怎么', 'bùzěnme'): 'not very; not much',
    ('人', 'rén'): 'person; people',
    ('别人', 'biérén'): 'other people',
    ('公司', 'gōngsī'): 'company; office',
    ('冷', 'lěng'): 'cold',
    ('一会儿', 'yíhuìr'): 'a moment; a while',
    ('分钟', 'fēnzhōng'): 'minute',
    ('多久', 'duōjiǔ'): 'how long; very long',
    ('有空', 'yǒukòng'): 'to be free (have time)',
    ('回头见', 'huítóujiàn'): 'see you later',
}

STRIP_SENSE = re.compile(r'^(CL:|variant of|old variant|used in|see |surname |abbr\. for|also written|also pr|Taiwan pr\.|\(loanword\)$)', re.I)


def marked(cedict_py):
    """'zhun3 bei4' -> 'zhǔnbèi'."""
    out = []
    for syl in cedict_py.split():
        syl = syl.replace('u:', 'v').lower()
        syl = re.sub(r'5$', '', syl)
        out.append(to_tone(syl).replace('v', 'ü'))
    return ''.join(out)


def norm(p):
    return re.sub(r"[\s'·-]", '', p.lower())


def toneless(p):
    return P.strip_tone(norm(p))


def load_cedict(path):
    d = {}
    line_re = re.compile(r'^(\S+) (\S+) \[([^\]]+)\] /(.*)/$')
    for line in open(path, encoding='utf-8'):
        if line.startswith('#'):
            continue
        m = line_re.match(line.strip())
        if not m:
            continue
        _, simp, py, senses = m.groups()
        d.setdefault(simp, []).append((marked(py), senses.split('/')))
    return d


def clean(senses):
    keep = []
    for s in senses:
        s = re.sub(r'\s*\((Taiwan|also pr|coll|lit\.|fig\.|CL:|loanword)[^)]*\)', '', s).strip()
        s = re.sub(r'; also pr\..*$', '', s)
        if not s or STRIP_SENSE.match(s):
            continue
        keep.append(s)
    if not keep:
        return ''
    text = keep[0]
    for s in keep[1:3]:
        if len(text) + len(s) + 2 > 48:
            break
        text += '; ' + s
    return text


def first_sense(senses):
    g = clean(senses)
    return g.split('; ')[0] if g else ''


def gloss(cedict, zh, py):
    key = (zh, norm(py))
    for (gz, gp), g in GRAMMAR.items():
        if gz == zh and norm(gp) == key[1]:
            return g
    for (gz, gp), g in GRAMMAR.items():  # multi-character words: tolerate neutral-tone spelling
        if len(zh) > 1 and gz == zh and toneless(gp) == toneless(py):
            return g
    entries = cedict.get(zh, [])
    # Proper-noun entries (capitalised pinyin) only win when the pinyin is capitalised too.
    if py and py[:1].islower():
        common = [e for e in entries if e[0][:1].islower()]
        entries = common or entries
    # The richest entry is usually the main one (e.g. 后 "after" rather than "empress").
    by_size = lambda es: sorted(es, key=lambda e: -len(e[1]))
    exact = by_size([e for e in entries if norm(e[0]) == norm(py)])
    loose = by_size([e for e in entries if toneless(e[0]) == toneless(py)])
    for e in exact + loose + by_size(entries):
        g = clean(e[1])
        if g:
            return g
    # Not in the dictionary: split into the longest dictionary words (交通拥堵 -> 交通 + 拥堵)
    if len(zh) > 1:
        parts, i = [], 0
        while i < len(zh):
            for j in range(len(zh), i, -1):
                if (zh[i:j] in cedict and j - i < len(zh)) or j == i + 1:
                    parts.append(gloss(cedict, zh[i:j], '').split('; ')[0])
                    i = j
                    break
        if all(parts):
            return ' + '.join(parts)
    return ''


OVERRIDES_FILE = Path(__file__).parent / 'zh-glossary-overrides.json'


def key_of(zh, py):
    return f'{zh}|{py.lower()}'


def main():
    cedict = load_cedict(sys.argv[1])
    overrides = json.load(open(OVERRIDES_FILE, encoding='utf-8')) if OVERRIDES_FILE.exists() else {}
    path = CONTENT_DIR / 'zh.json'
    data = json.load(open(path, encoding='utf-8'))
    keys = {}
    count = 0

    def walk(o):
        nonlocal count
        if isinstance(o, dict):
            if isinstance(o.get('target'), str) and P.HAN.search(o['target']):
                segs = P.segments(o['target'])
                for it in segs:
                    if isinstance(it, list):
                        keys[key_of(it[1], it[0])] = (it[1], it[0].lower())
                o['segments'] = segs
                o['pinyin'] = ''.join(it if isinstance(it, str) else it[0] for it in segs)
                count += 1
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    glossary, missing = {}, []
    for k, (zh, py) in sorted(keys.items()):
        g = overrides.get(k) or gloss(cedict, zh, py)
        if g:
            glossary[k] = g
        else:
            missing.append(k)
    data['glossary'] = glossary
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{count} phrases, {len(glossary)} glossed words, {len(missing)} without a meaning')
    if missing:
        print('no gloss for:', ' '.join(missing))


if __name__ == '__main__':
    main()
