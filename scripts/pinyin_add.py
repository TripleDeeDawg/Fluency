"""Add Hanyu Pinyin to the Chinese course content.

Usage: python scripts/pinyin_add.py zh vocab-zh
Writes a `pinyin` field next to every `target` (and namePinyin/descriptionPinyin)
in public/content/<name>.json. Needs: pip install pypinyin jieba
"""
import json,re,sys
import jieba
from pypinyin import pinyin, lazy_pinyin, Style
HAN=re.compile(r'[一-鿿]')
PUNCT={'，':',','。':'.','！':'!','？':'?','、':',','；':';','：':':','“':'\u2039','”':'\u203a','’':"'",'‘':"'",'（':'(','）':')','…':'...','—':'-','　':' '}
def tone_of(syl):
    for t,chars in enumerate(['āēīōūǖ','áéíóúǘ','ǎěǐǒǔǚ','àèìòùǜ'],1):
        if any(c in syl for c in chars): return t
    return 0
MODAL_PREV={'我','你','他','她','我们','你们','他们','咱们','今天','现在','今天下午','明天','今晚','晚上','早上','下午','它','大家','我们都','都','还','也','就','必须'}
NO_ERHUA={'儿童','女儿','儿子','婴儿','婴儿车','儿女','孤儿','幼儿','儿科'}
DE_FULL={'觉得':'juéde','记得':'jìde','懂得':'dǒngde','使得':'shǐde','值得':'zhídé','不得不':'bùdébù','值得注意':'zhídé zhùyì','值得怀疑':'zhídé huáiyí'}
OVERRIDE={'系好':'jìhǎo','系得松':'jìde sōng','请系':'qǐng jì','并系':'bìng jì','长时间':'chángshíjiān','多长时间':'duō chángshíjiān','排长队':'pái chángduì','散长步':'sàn chángbù','长距离':'chángjùlí','很长':'hěn cháng','长':'cháng','长班':'chángbān','成行':'chéngxíng','同行':'tóngxíng','弹':'tán','弹奏':'tánzòu','弹奏乐器':'tánzòu yuèqì','弹得':'tán de','我弹':'wǒ tán','教':'jiāo','我教':'wǒ jiāo','他教':'tā jiāo','教过':'jiāoguo','教课':'jiāokè','教会':'jiāohuì','地切':'de qiē','地':'de','调':'tiáo','调小':'tiáoxiǎo','调低':'tiáodī','糖分':'tángfèn','重写':'chóngxiě','重玩':'chóngwán','两只手':'liǎng zhī shǒu','还款':'huánkuǎn','过觉':'guo jiào','好觉':'hǎo jiào','背着':'bēizhe','脏':'zāng','妻子':'qīzi','巴塞罗那':'Bāsàiluónà','不切实际':'bùqièshíjì'}
for _w in OVERRIDE: jieba.add_word(_w,100000)
PROPER={'伦敦':'Lúndūn','西班牙':'Xībānyá','约翰':'Yuēhàn','意大利':'Yìdàlì','日本':'Rìběn','马德里':'Mǎdélǐ','亚历克斯':'Yàlìkèsī','加拿大':'Jiānádà','美国':'Měiguó','欧洲':'Ōuzhōu','巴黎':'Bālí','南美洲':'Nán Měizhōu','美洲':'Měizhōu','莎拉':'Shālā','马克':'Mǎkè','加西亚':'Jiāxīyà','橡树街':'Xiàngshù Jiē','松树街':'Sōngshù Jiē','中央广场站':'Zhōngyāng Guǎngchǎng Zhàn','中央广场':'Zhōngyāng Guǎngchǎng','多伦多':'Duōlúnduō','奥利弗':'Àolìfú','马可':'Mǎkě','布鲁诺':'Bùlǔnuò','拉斐尔':"Lāfěi'ěr",'法国':'Fǎguó','玛丽亚':'Mǎlìyà','迈克尔':"Màikè'ěr",'亚洲':'Yàzhōu','马克斯':'Mǎkèsī','索非亚':'Suǒfēiyà','茱莉亚':'Zhūlìyà','克拉拉':'Kèlālā','健治':'Jiànzhì','尤瑟夫':'Yóusèfū','主街':'Zhǔ Jiē','巴塞罗那':'Bāsàiluónà','保罗':'Bǎoluó','索菲':'Suǒfēi','史密斯':'Shǐmìsī','戴维斯':'Dàiwéisī','玛丽':'Mǎlì','艾米丽':'Àimǐlì','罗伯特':'Luóbótè','詹妮弗':'Zhānnīfú','凯文':'Kǎiwén','安娜':'Ānnà','史蒂文':'Shǐdìwén','丽莎':'Lìshā','布莱恩':"Bùlái'ēn",'巴西':'Bāxī','龙与地下城':'Lóng yǔ Dìxiàchéng','东京':'Dōngjīng','丰田':'Fēngtián','凯撒':'Kǎisǎ','戴维':'Dàiwéi','尼娜':'Nínà','丹尼尔':"Dānní'ěr",'埃琳娜':'Āilínnà','艾琳娜':'Àilínnà','詹姆斯':'Zhānmǔsī','大卫':'Dàwèi','莉娜':'Lìnà','托马斯':'Tuōmǎsī','中国':'Zhōngguó','北京':'Běijīng','上海':'Shànghǎi','英国':'Yīngguó','德国':'Déguó','俄罗斯':'Éluósī','葡萄牙':'Pútáoyá','墨西哥':'Mòxīgē','以太坊':'Yǐtàifāng','中文':'Zhōngwén','汉语':'Hànyǔ','英语':'Yīngyǔ','英文':'Yīngwén','日语':'Rìyǔ','法语':'Fǎyǔ','德语':'Déyǔ','俄语':'Éyǔ','西班牙语':'Xībānyáyǔ','意大利语':'Yìdàlìyǔ','葡萄牙语':'Pútáoyáyǔ','普通话':'Pǔtōnghuà','约翰·史密斯':'Yuēhàn Shǐmìsī'}
OVERRIDE.update(PROPER)
OVERRIDE.update({'这个':'zhège','那个':'nàge','哪个':'nǎge'})
# Words whose last syllable is neutral (unstressed) in the standard dictionary (现代汉语词典)
NEUTRAL={'衣服':'yīfu','东西':'dōngxi','朋友':'péngyou','喜欢':'xǐhuan','时候':'shíhou','知道':'zhīdao','认识':'rènshi','休息':'xiūxi','漂亮':'piàoliang','舒服':'shūfu','清楚':'qīngchu','明白':'míngbai','告诉':'gàosu','地方':'dìfang','意思':'yìsi','事情':'shìqing','关系':'guānxi','客气':'kèqi','麻烦':'máfan','暖和':'nuǎnhuo','窗户':'chuānghu','耳朵':'ěrduo','眼睛':'yǎnjing','名字':'míngzi','打算':'dǎsuan','学生':'xuésheng','丈夫':'zhàngfu','早上':'zǎoshang','晚上':'wǎnshang','头发':'tóufa','消息':'xiāoxi','商量':'shāngliang','收拾':'shōushi','热闹':'rènao','凉快':'liángkuai','认得':'rènde','姑娘':'gūniang','多少':'duōshao','这么':'zhème','那么':'nàme','怎么':'zěnme','什么':'shénme','力气':'lìqi','生意':'shēngyi','太阳':'tàiyang','月亮':'yuèliang','大夫':'dàifu','师傅':'shīfu','护士':'hùshi','本事':'běnshi','聪明':'cōngming','糊涂':'hútu','厉害':'lìhai','脾气':'píqi','葡萄':'pútao','规矩':'guīju','笑话':'xiàohua','故事':'gùshi','下巴':'xiàba','尾巴':'wěiba','嘴巴':'zuǐba','玻璃':'bōli','部分':'bùfen','爸爸':'bàba','妈妈':'māma','哥哥':'gēge','姐姐':'jiějie','妹妹':'mèimei','弟弟':'dìdi','爷爷':'yéye','奶奶':'nǎinai','宝宝':'bǎobao','谢谢':'xièxie','先生':'xiānsheng','意识':'yìshi','精神':'jīngshen','高兴':'gāoxìng','咱们':'zánmen','我们':'wǒmen','舌头':'shétou','枕头':'zhěntou','馒头':'mántou','喜欢上':'xǐhuan shàng','家伙':'jiāhuo','伙计':'huǒji','行李':'xíngli','苍蝇':'cāngying','困难':'kùnnan','提防':'dīfang','招呼':'zhāohu','照顾':'zhàogù','衣裳':'yīshang','钥匙':'yàoshi','鼻子':'bízi','位置':'wèizhi','算计':'suànji','嘱咐':'zhǔfu','吩咐':'fēnfu','合同':'hétong','动静':'dòngjing','模糊':'móhu','含糊':'hánhu','马虎':'mǎhu','老实':'lǎoshi','结实':'jiēshi','踏实':'tāshi','扎实':'zhāshi','实在':'shízai','利索':'lìsuo','俐落':'lìluo','软和':'ruǎnhuo','暖和和':'nuǎnhuōhuō','亲戚':'qīnqi','邻居':'línjū','早晨':'zǎochen','窗帘':'chuānglián','西瓜':'xīguā','萝卜':'luóbo','豆腐':'dòufu','包子':'bāozi','饺子':'jiǎozi','点心':'diǎnxin','黄瓜':'huánggua','芝麻':'zhīma','核桃':'hétao','石榴':'shíliu','胭脂':'yānzhi','头疼':'tóuténg'}
for _k in ('高兴','照顾','邻居','窗帘','西瓜','头疼','实在','暖和和','俐落'): NEUTRAL.pop(_k)
OVERRIDE.update(NEUTRAL)
OVERRIDE.update({'泰拳':'tàiquán','比特币':'bǐtèbì','先生':'xiānsheng'})
for _w in OVERRIDE: jieba.add_word(_w,100000)
NEW_WORDS='无法成行 慢慢地 电子竞技 桌游 卡牌 播客 食材 网课 观鸟 麸质 愿景 入职 增肌 编舞 博主 修图 减脂 数独 钩织 工坊 摆盘 玛芬 储物 点餐 月付 看诊 赠饮 送餐 梳毛 肌群 预判 控笔 软笔 完赛 嘻哈舞 意式 前菜 全熟 汤力 样衣 正装 满房 拆包'.split()
for _w in NEW_WORDS: jieba.add_word(_w,100000)
PRONOUNS='我你他她它您'
PRONOUN_WORDS={'我们','你们','他们','她们','它们','您们','你好','您好','他人','他乡','我国','自我','你我','他俩','她俩','我俩','你俩','它俩'}
NUMS='一二两三四五六七八九十百千万几半每'
MEASURES=set('个 杯 张 天 年 岁 次 本 只 位 件 辆 点 周 号 遍 种 块 双 条 家 间 层 瓶 份 句 片 座 套 站 栋 步 碗 盘 支 把 台 部 首 门 节 课 场 顿 封 篇 架 顶 枚 株 朵 款 趟 盒 袋 包 斤 米 楼 口 名 人 样 些 下 会 段 群 批 堆 对 副 face'.split())|{'公里','分钟','小时','个月','星期','公斤','美元','欧元','英里'}
KEEP_NUM={'一下','一些','一样','一点','一会','一起','一直','一定','一切','一般','一边','一面','一口','一家','一天到晚','一人','这个','那个','哪个','每个','几个','一部','一份','一位','一句','一段','一场','一时','一度','一样','一流','一体','一同','一并'}
KEEP_NUM-= {'一份','一位','一句','一段','一场','一人','一口','一家','一部','每个','几个'}
def strip_tone(x):
    return x.translate(str.maketrans('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ','aaaaeeeeiiiioooouuuuüüüü'))
def sandhi(sy,chars,ntone=0):
    n=len(chars)
    for i,c in enumerate(chars):
        nxt=tone_of(sy[i+1]) if i+1<n else (ntone if n==1 or c=='不' else 0)
        if c=='不' and sy[i]=='bù' and nxt==4: sy[i]='bú'
        if c=='一' and sy[i] in('yī','yí','yì'):
            prev=chars[i-1] if i else ''
            nc=chars[i+1] if i+1<n else ''
            if (i==n-1 and not nxt) or (prev and prev in '第十二三四五六七八九百千万唯统同之周期星') or (nc and nc in '月号楼日') or (not nc and prev): sy[i]='yī'
            elif prev and nc and prev==nc and prev!='一': sy[i]='yi'
            elif nxt==4: sy[i]='yí'
            elif nxt in(1,2,3): sy[i]='yì'
            else: sy[i]='yī'
    return sy
def word_py(w,prev='',nxt='',ntone=0):
    chars=list(w)
    if w=='长' and nxt.startswith('得'): return 'zhǎng'
    if w in OVERRIDE: return OVERRIDE[w]
    sy=[x[0] for x in pinyin(w,style=Style.TONE,heteronym=False)]
    if w in DE_FULL:
        txt=DE_FULL[w]
        if ' ' not in txt: return txt
        return txt
    for i,c in enumerate(chars):
        if c=='得':
            if len(w)==1:
                if nxt=='了' and prev in('我','你','他','她'): sy[i]='dé'
                elif prev in MODAL_PREV: sy[i]='děi'
                else: sy[i]='de'
            elif w.startswith('得') and w[1:2] in '到出': sy[i]='dé'
            elif w[:2] in('取得','获得','赢得') and i==1: sy[i]='dé'
            else: sy[i]='de'
        if c=='个': sy[i]='gè'
        if c=='不' and len(w)==3 and i==1 and not w.startswith('绝'): sy[i]='bu'
        if c=='儿' and len(w)>=2 and w not in NO_ERHUA and i>0:
            sy[i-1]=sy[i-1]+'r'; sy[i]=''
    if len(w)==2 and w[0]==w[1] and w[0] in '谢妈爸哥姐弟妹奶爷叔婶舅姨看试想说帮走聊听尝问坐歇猜找玩写读笑逛转':
        sy[1]=strip_tone(sy[1])
    if len(w)==2 and w[0]=='不' and w[1] in '到了见懂开起清动完住着' and len(prev)==1 and HAN.match(prev) and prev not in '我你他她它也都就还很太又':
        sy[0]='bu'
    if w=='一':
        if (prev and prev[-1] in '第十二三四五六七八九百千万唯统同之周期星') or (nxt[:1] and nxt[:1] in '月号楼日'): return 'yī'
    sy=sandhi(sy,chars,ntone)
    for i in range(1,len(sy)):
        if sy[i][:1] in 'aāáǎàeēéěèoōóǒò' and sy[i] and any(sy[:i]) : sy[i]="'"+sy[i]
    n=len(sy)
    if n>=4:
        cuts=list(range(0,n,2))
        if n%2: cuts=cuts[:-1]
        parts=[''.join(sy[a:(cuts[k+1] if k+1<len(cuts) else n)]) for k,a in enumerate(cuts)]
        res=' '.join(parts)
    else: res=''.join(sy)
    return res.replace('diànzi','diànzǐ')
def ntone(w):
    if not HAN.match(w[:1]): return 0
    return tone_of(pinyin(w[0],style=Style.TONE)[0][0])
def split_tokens(toks):
    out=[]
    for w in toks:
        if w in OVERRIDE or w in DE_FULL or len(w)<2: out.append(w); continue
        # pronoun + verb glued (我累 -> 我 累)
        if w[0] in PRONOUNS and w not in PRONOUN_WORDS and not w.startswith(tuple(PRONOUN_WORDS)):
            out.extend(split_tokens([w[0],w[1:]])); continue
        if w[:2] in PRONOUN_WORDS and len(w)>2 and w not in OVERRIDE:
            out.extend(split_tokens([w[:2],w[2:]])); continue
        # object pronoun written separately (爱你 -> ài nǐ), but not 其他/吉他/自我/迷你
        if w[-1] in PRONOUNS and w not in ('迷你','自我','其他','吉他','你我','无他') and w[:-1] not in PRONOUNS:
            out.extend(split_tokens([w[:-1]])); out.append(w[-1]); continue
        # degree adverb written separately (很快 -> hěn kuài)
        if w[0] in '很太' and w not in ('太阳','太空','太太','太极','太平洋','太平'):
            out.append(w[0]); out.extend(split_tokens(list(jieba.cut(w[1:],HMM=False)))); continue
        # 不 + simple verb written separately (不吃 -> bù chī)
        if len(w)==2 and w[0]=='不' and w[1] in '吃喝去来看说做买写读听走住睡玩': out.append('不'); out.append(w[1]); continue
        # verb + 在 (坐在 -> zuò zài)
        if len(w)==2 and w[1]=='在' and w not in ('现在','正在','存在','实在','自在','所在','好在','不在','还在','都在','就在'):
            out.append(w[0]); out.append('在'); continue
        # 更/再 + word (更糟 -> gèng zāo), keeping lexical words
        if len(w)>=2 and w[0] in '更再' and w not in ('更新','更换','更改','更加','更是','更新过程','再见','再说','再次','再也','再三','再度'):
            out.append(w[0]); out.extend(split_tokens(list(jieba.cut(w[1:],HMM=False)))); continue
        # single verb + dictionary word glued (喝咖啡, 仔细听, 向左转)
        if len(w)>=3 and w[0] in '喝吃看听说买做写读玩打向' and jieba.dt.FREQ.get(w[1:]):
            out.append(w[0]); out.extend(split_tokens([w[1:]])); continue
        if len(w)>=3 and w[-1] in '听看说写读走吃喝' and jieba.dt.FREQ.get(w[:-1]):
            out.extend(split_tokens([w[:-1]])); out.append(w[-1]); continue
        # aspect particle 了 written separately (except lexical 为了/除了/罢了/算了, ...不了 = liǎo)
        if w.endswith('了') and w not in ('为了','除了','罢了','算了','了了') and not w.endswith('不了'):
            out.extend(split_tokens([w[:-1]])); out.append('了'); continue
        # numeral + measure word written separately (一个 -> yí gè, 五公里 -> wǔ gōnglǐ)
        m=re.fullmatch('(['+NUMS+']+)(.+)',w)
        if m and w not in KEEP_NUM and m.group(2) in MEASURES and not (m.group(1)=='一' and m.group(2) in '下些样点会'):
            out.append(m.group(1)); out.append(m.group(2)); continue
        out.append(w)
    return out
def tokenize(t):
    """Return [(zh, pinyin)] for Han words and [(None, text)] for everything else."""
    segs=re.findall(r'[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+',t)
    jt=[]
    for sg in segs:
        jt.extend(split_tokens(list(jieba.cut(sg,HMM=False))) if HAN.match(sg) else [sg])
    toks=[]
    for ji,w in enumerate(jt):
        if HAN.match(w):
            toks.append((w,word_py(w,jt[ji-1] if ji else '',jt[ji+1] if ji+1<len(jt) else '',ntone(jt[ji+1]) if ji+1<len(jt) else 0)))
        elif HAN.search(w): raise ValueError(w)
        else:
            # non-Han run: split into CJK punctuation / other pieces
            toks.extend((None,x) for x in re.findall(r'[，。！？、；：“”‘’（）…—　]|[^，。！？、；：“”‘’（）…—　]+',w))
    return toks
def segments(t):
    """Pinyin as a list: plain strings (spaces/punctuation) and [pinyin, hanzi] word pairs."""
    OPEN={'\u2039':'\x01"','(':'\x01('}  # opening marks: no space after them
    out=[]  # items: str or [py, zh]
    def space():
        if out and out[-1]!=' ' and not (isinstance(out[-1],str) and out[-1].startswith('\x01')): out.append(' ')
    for zh,s in tokenize(t):
        if zh is None:
            s=''.join(PUNCT.get(c,c) for c in s)
            if re.fullmatch(r'\s*',s): space(); continue
            if s in OPEN: space(); out.append(OPEN[s]); continue
            if re.fullmatch(r'[,.!?;:)\u203a\'-]+',s):
                while out and out[-1]==' ': out.pop()
                out.append(s.replace('\u203a','"')); continue
            space(); out.append(s.strip()); continue
        space(); out.append([s,zh])
    while out and out[-1]==' ': out.pop()
    out=[it.replace('\x01','') if isinstance(it,str) else it for it in out]
    # capitalise sentence starts
    cap=True
    for it in out:
        if isinstance(it,list):
            if cap: it[0]=it[0][:1].upper()+it[0][1:]
            cap=False
        elif it.strip():
            if re.search(r'[.!?]"?$',it): cap=True
            elif re.search(r'[A-Za-z0-9]',it): cap=False
    return out
def py(t):
    return ''.join(it if isinstance(it,str) else it[0] for it in segments(t))
def walk(o,fn):
    if isinstance(o,dict):
        if 'target' in o and HAN.search(o['target']): o['pinyin']=fn(o['target'])
        for k,pk in (('nameTarget','namePinyin'),('descriptionTarget','descriptionPinyin')):
            if o.get(k) and HAN.search(o[k]): o[pk]=fn(o[k])
        for v in list(o.values()): walk(v,fn)
    elif isinstance(o,list):
        for v in o: walk(v,fn)
if __name__=='__main__':
    for f in sys.argv[1:]:
        p=f'public/content/{f}.json'
        d=json.load(open(p)); walk(d,py)
        json.dump(d,open(p,'w'),ensure_ascii=False,separators=(',',':'))
        print(f,'done')
