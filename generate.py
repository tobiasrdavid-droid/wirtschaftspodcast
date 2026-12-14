import asyncio, datetime, pathlib, xml.etree.ElementTree as ET
import feedparser, edge_tts
from zoneinfo import ZoneInfo
from email.utils import format_datetime
from urllib.parse import quote
root=pathlib.Path("docs")
root.mkdir(exist_ok=True)
base="https://tobiasrdavid-droid.github.io/wirtschaftspodcast/"
now=datetime.datetime.now(ZoneInfo("Europe/Berlin"))
day=now.date().isoformat()
items=[]
for query in ["Wirtschaft Konjunktur when:1d","Börse Aktien when:1d","Energie Rohstoffe when:1d","Industrie Deutschland when:1d","Weltwirtschaft when:1d"]:
    feed=feedparser.parse("https://news.google.com/rss/search?q="+quote(query)+"&hl=de&gl=DE&ceid=DE:de")
    for e in feed.entries:
        title=e.title.rsplit(" - ",1)[0]
        if title not in [x[0] for x in items]:
            items.append((title,e.get("source",{}).get("title","Nachrichtenquelle"),e.link))
            break
if len(items)<5: raise RuntimeError("Not enough news")
script="Guten Morgen. Willkommen bei Wirtschaft in fünf Minuten. Hier sind fünf aktuelle Schlagzeilen. "
for i,(title,source,link) in enumerate(items,1):
    script+=f"Meldung {i}. {title}. Das berichtet {source}. "
script+="Das war der heutige Überblick. Die Quellen findest du in den Folgenotizen. Einen guten Start in den Tag."
mp3=root/(day+".mp3")
asyncio.run(edge_tts.Communicate(script,"de-DE-ConradNeural",rate="-5%").save(str(mp3)))
rss=root/"feed.xml"
if rss.exists(): tree=ET.parse(rss); channel=tree.getroot().find("channel")
else:
    tree=ET.ElementTree(ET.Element("rss",version="2.0"))
    channel=ET.SubElement(tree.getroot(),"channel")
    for k,v in {"title":"Wirtschaft in 5 Minuten","link":base,"description":"Tägliche Wirtschaftsschlagzeilen auf Deutsch","language":"de-de"}.items(): ET.SubElement(channel,k).text=v
for item in channel.findall("item"):
    if item.findtext("guid")==base+mp3.name: channel.remove(item)
item=ET.Element("item")
for k,v in {"title":"Wirtschaftsüberblick – "+day,"guid":base+mp3.name,"pubDate":format_datetime(now),"description":"\n".join(f"{t} ({s}): {l}" for t,s,l in items)}.items(): ET.SubElement(item,k).text=v
ET.SubElement(item,"enclosure",url=base+mp3.name,length=str(mp3.stat().st_size),type="audio/mpeg")
channel.insert(4,item)
for old in channel.findall("item")[30:]:
    name=old.findtext("guid").rsplit("/",1)[-1]
    (root/name).unlink(missing_ok=True)
    channel.remove(old)
tree.write(rss,encoding="utf-8",xml_declaration=True)
(root/"index.html").write_text('<h1>Wirtschaft in 5 Minuten</h1><a href="feed.xml">Podcast RSS</a>',encoding="utf-8")
