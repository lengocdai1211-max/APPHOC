# -*- coding: utf-8 -*-
"""
ENGLISH LEARNING ACADEMY  -  Ứng dụng học tiếng Anh (Streamlit)
================================================================
Các phần chính:
  - Màn hình mở đầu: nhập tên, tự lưu / khôi phục tiến độ học (user_data/*.json)
  - Kiểm tra ngữ pháp | Writing | Listening | Reading | Speaking | Tiến độ
  - Trợ lý AI & nguồn ngoài: ChatGPT (OpenAI), Gemini, Claude, YouTube, Google,
    Wikipedia, từ điển trực tuyến

Chạy:   pip install -r requirements.txt
        streamlit run app.py

API key (tuỳ chọn) đặt trong .streamlit/secrets.toml hoặc biến môi trường:
  OPENAI_API_KEY, GEMINI_API_KEY (hoặc GOOGLE_API_KEY), ANTHROPIC_API_KEY
Tên model có thể sửa ngay trong thanh bên (mục "Cài đặt AI").
"""

import base64
import difflib
import hashlib
import io
import json
import os
import random
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import requests
import streamlit as st
from gtts import gTTS

try:  # tuỳ chọn: lấy phụ đề YouTube
    from youtube_transcript_api import YouTubeTranscriptApi
except Exception:  # pragma: no cover
    YouTubeTranscriptApi = None


# =========================================================
# 1. CẤU HÌNH GIAO DIỆN
# =========================================================

st.set_page_config(
    page_title="English Learning Academy",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .main-title {font-size: 36px; font-weight: 800; color: #2563EB; text-align: center;}
    .sub-title {text-align: center; color: #64748b; font-size: 16px; margin-bottom: 8px;}
    .ok {color: #15803d; font-weight: 600;}
    .miss {color: #dc2626; text-decoration: underline;}
    .wrong {color: #dc2626; font-weight: 700;}
    .said {color: #64748b; font-style: italic;}
    .extra {color: #d97706;}
    .diffbox {line-height: 2; font-size: 17px; padding: 10px 14px; border-radius: 10px;
              background: rgba(100,116,139,0.10);}
</style>
""",
    unsafe_allow_html=True,
)

LEVELS = ["A2", "B1", "B2", "C1"]

MENU_HOME = "🏠 Trang chủ"
MENU_GRAMMAR = "📝 Kiểm tra ngữ pháp"
MENU_WRITING = "✍️ Writing"
MENU_LISTENING = "🎧 Listening"
MENU_READING = "📚 Reading"
MENU_SPEAKING = "🎤 Speaking"
MENU_PROGRESS = "📊 Tiến độ"
MENU_AI = "🤖 Trợ lý AI & Nguồn ngoài"
MENUS = [MENU_HOME, MENU_GRAMMAR, MENU_WRITING, MENU_LISTENING,
         MENU_READING, MENU_SPEAKING, MENU_PROGRESS, MENU_AI]

SKILLS = ["grammar", "writing", "listening", "reading", "speaking"]
SKILL_LABEL = {
    "grammar": "Ngữ pháp", "writing": "Writing", "listening": "Listening",
    "reading": "Reading", "speaking": "Speaking",
}
SKILL_MENU = {
    "grammar": MENU_GRAMMAR, "writing": MENU_WRITING, "listening": MENU_LISTENING,
    "reading": MENU_READING, "speaking": MENU_SPEAKING,
}

DATA_DIR = Path(os.getenv("ELA_DATA_DIR", "user_data"))
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

UA = {"User-Agent": "EnglishLearningAcademy/2.0 (educational app)"}

CONNECTORS = [
    "and", "but", "or", "so", "because", "since", "as", "although", "though",
    "even though", "despite", "in spite of", "however", "therefore", "moreover",
    "furthermore", "in addition", "for example", "for instance", "on the other hand",
    "nevertheless", "whereas", "while", "unless", "if", "in conclusion", "firstly",
    "secondly", "finally", "not only", "both",
]


# =========================================================
# 2. DỮ LIỆU: NGỮ PHÁP (theo tài liệu tổng hợp ngữ pháp cơ bản)
#    Mỗi câu: (câu hỏi, đáp án đúng, [3 đáp án sai], giải thích)
# =========================================================

GRAMMAR = {
    "tenses": {
        "title": "1. Các thì cơ bản",
        "theory": """
| Thì | Công thức | Cách dùng | Dấu hiệu |
|---|---|---|---|
| Hiện tại đơn | S + V(s/es) / do-does not + V | Thói quen, lịch trình, sự thật hiển nhiên | always, usually, often, every..., once/twice... |
| Hiện tại tiếp diễn | S + am/is/are + V-ing | Đang xảy ra lúc nói; dự định tương lai | now, at the moment, right now, Look!, Listen! |
| Quá khứ đơn | S + V2/ed; didn't + V; was/were | Việc đã xảy ra và chấm dứt trong quá khứ | yesterday, ago, last..., in + mốc quá khứ |
| Quá khứ tiếp diễn | S + was/were + V-ing | Đang xảy ra tại 1 thời điểm quá khứ; bị hành động khác cắt ngang | at 3pm yesterday, while, when |
| Tương lai đơn | S + will + V | Quyết định tức thì, dự đoán (không chắc chắn) | tomorrow, next..., in + thời gian |
| Tương lai gần | S + be going to + V | Kế hoạch, tiên đoán có căn cứ | tomorrow, next week, nhìn dấu hiệu hiện tại |
| Hiện tại hoàn thành | S + have/has + V3/ed | Từ quá khứ kéo dài đến hiện tại; trải nghiệm; không rõ mốc thời gian | since, for, yet, already, just, recently, ever, never, so far |
| Quá khứ hoàn thành | S + had + V3/ed | Việc xảy ra trước một hành động khác trong quá khứ | before, after (hành động trước → QKHT, sau → QKĐ) |
""",
        "questions": [
            ("The sun ______ in the east.", "rises", ["is rising", "rose", "has risen"],
             "Sự thật hiển nhiên → Hiện tại đơn."),
            ("Look! The children ______ in the garden.", "are playing", ["play", "played", "have played"],
             "'Look!' là dấu hiệu của Hiện tại tiếp diễn."),
            ("I ______ my grandparents three days ago.", "visited", ["visit", "have visited", "am visiting"],
             "'ago' → Quá khứ đơn."),
            ("I ______ a shower when the doorbell rang.", "was taking", ["took", "have taken", "take"],
             "Hành động đang diễn ra (QKTD) bị hành động khác (QKĐ - rang) cắt ngang."),
            ("Look at those dark clouds! It ______ rain.", "is going to", ["will", "rains", "rained"],
             "Tiên đoán có căn cứ (nhìn thấy mây đen) → be going to."),
            ("She ______ here since 2000.", "has lived", ["lives", "lived", "is living"],
             "'since + mốc thời gian' → Hiện tại hoàn thành."),
            ("She went out after she ______ her homework.", "had finished", ["finished", "has finished", "was finishing"],
             "Hành động xảy ra trước → Quá khứ hoàn thành; hành động sau → Quá khứ đơn."),
            ("The phone is ringing. - I ______ answer it.", "will", ["am going to", "have", "answered"],
             "Quyết định tức thì tại thời điểm nói → will."),
            ("They ______ the project for two years.", "have been working on", ["worked on", "are working on", "will work on"],
             "'for + khoảng thời gian' (đến hiện tại) → Hiện tại hoàn thành (tiếp diễn)."),
        ],
    },
    "verb_forms": {
        "title": "2. Các dạng của động từ (V / to V / V-ing)",
        "theory": """
**V nguyên mẫu (V0):** help/make/let + V0; sau modal verbs (can, could, may, might, should, will); would rather + V0 + than + V0.

**to V:** ask/tell + O + to V; It + be + adj + to V; It takes + O + thời gian + to V; sau want, hope, plan, decide, expect, intend, agree, refuse, promise, offer, try, attempt, manage, fail, arrange, afford, prepare, encourage, persuade, allow, need, learn, seem, appear, tend, pretend, demand; Verb + how/what/when/where/which/why + to V; Verb + O + to V (advise, allow, enable, encourage, force, invite, order, permit, remind, urge...).

**V-ing:** làm chủ ngữ/bổ ngữ; sau giới từ (in, on, at, of, to, by, from, for, without); sau enjoy, love, like, dislike, hate, prefer, finish, quit, stop, postpone, delay, avoid, keep, continue, risk, imagine, consider, mind, regret, miss, suggest, recommend, practice, deny, admit, discuss;
cấu trúc: It's no use/no good, There's no point (in), It's (not) worth, have difficulty (in), spend/waste time/money, be/get used to, Would you mind, be busy, What/How about, go + V-ing, look forward to, be responsible for, be capable of.
""",
        "questions": [
            ("My mother lets me ______ to the party late.", "go", ["to go", "going", "went"],
             "let + O + V nguyên mẫu."),
            ("It is important ______ for the TOEIC exam.", "to study", ["study", "studying", "studied"],
             "It + be + adj + to V."),
            ("She enjoys ______ to music.", "listening", ["listen", "to listen", "listened"],
             "enjoy + V-ing."),
            ("He decided ______ a new car.", "to buy", ["buying", "buy", "bought"],
             "decide + to V."),
            ("We look forward to ______ you next week.", "seeing", ["see", "saw", "seen"],
             "look forward to + V-ing (to là giới từ)."),
            ("I would rather ______ music than watch movies.", "listen", ["to listen", "listening", "listened"],
             "would rather + V0 + than + V0."),
            ("My dad asks me ______ my homework.", "to do", ["do", "doing", "did"],
             "ask + O + to V."),
            ("It takes two hours ______ to the beach.", "to go", ["go", "going", "gone"],
             "It takes + (O) + thời gian + to V."),
            ("They avoided ______ the problem.", "discussing", ["discuss", "to discuss", "discussed"],
             "avoid + V-ing."),
            ("He discovered how ______ the safe.", "to open", ["open", "opening", "opened"],
             "Verb + how + to V."),
            ("She was busy ______ for the exam.", "preparing", ["prepare", "to prepare", "prepared"],
             "be busy + V-ing."),
            ("Her boss encouraged her ______ again.", "to try", ["try", "trying", "tried"],
             "Verb + O + to V (encourage + O + to V)."),
        ],
    },
    "word_forms": {
        "title": "3. Từ loại (N / Adj / Adv / V)",
        "theory": """
- **Danh từ (N):** đuôi -ion, -ment, -ence, -ance, -ness, -ity, -ship, -dom, -hood, -ism (vật); -or, -er, -ee, -ant, -ist (người). Đứng sau mạo từ, tính từ sở hữu, many/some/any/much, sau tính từ; làm chủ ngữ.
- **Tính từ (Adj):** đuôi -ful, -less, -al, -ble, -ant, -ary, -ive, -ous, -ish, -y, -like, -ic, -ed, -ing. Đứng trước N, sau be, sau động từ tri giác (see, look, sound, taste...), keep/find/stay + O + adj; adj + enough + to V; too + adj + to V.
- **Trạng từ (Adv):** adj + ly; đứng đầu/cuối mệnh đề, sau V, trước adj. Ngoại lệ: fast, hard, well, late, early.
- **Động từ (V):** đuôi -en, -ize, -ate, -fy; đứng sau chủ ngữ, trợ động từ, modal verbs, to.
- **Adj đuôi -ing** nói về bản chất của sự vật/người (The book is *interesting*); **adj đuôi -ed** nói về cảm xúc bị tác động (She is *interested* in...).
""",
        "questions": [
            ("The ______ of the new policy took six months.", "implementation", ["implement", "implemented", "implementing"],
             "Sau 'the' cần danh từ; đuôi -tion là danh từ."),
            ("She is a very ______ employee.", "responsible", ["responsibility", "responsibly", "responsibilities"],
             "Trước danh từ 'employee' cần tính từ."),
            ("He works ______ to meet the deadline.", "hard", ["hardly", "hardness", "harden"],
             "'hard' vừa là adj vừa là adv (chăm chỉ); 'hardly' nghĩa là hầu như không."),
            ("The company decided to ______ its services.", "expand", ["expansion", "expansive", "expansively"],
             "Sau 'to' cần động từ nguyên mẫu."),
            ("I was ______ in the lecture.", "interested", ["interesting", "interest", "interestingly"],
             "Adj đuôi -ed chỉ cảm xúc của người."),
            ("The film was so ______ that we watched it twice.", "fascinating", ["fascinated", "fascinate", "fascination"],
             "Adj đuôi -ing mô tả tính chất của sự vật (bộ phim)."),
            ("She kept the room ______.", "clean", ["cleanly", "cleaning", "cleanliness"],
             "keep + O + adj."),
            ("He is ______ tired to work.", "too", ["enough", "very", "so"],
             "too + adj + to V (quá... để không thể)."),
            ("She is strong ______ to lift the box.", "enough", ["too", "very", "so"],
             "adj + enough + to V."),
            ("It sounds ______.", "interesting", ["interestingly", "interest", "interests"],
             "Sau động từ tri giác (sound) dùng tính từ."),
            ("The ______ starts at 10 a.m. in the main conference room.", "meeting", ["meet", "meetly", "met"],
             "Sau 'The' và làm chủ ngữ cần danh từ (meeting)."),
        ],
    },
    "comparison": {
        "title": "4. So sánh",
        "theory": """
- **So sánh bằng:** as + adj + as; the same as. *She is as tall as her brother.*
- **So sánh hơn:** adj ngắn + -er + than; more + adj dài + than. *She is taller than her sister.*
- **So sánh nhất:** the + adj-est; the most + adj dài. *She is the tallest in her class.*
- **Bất quy tắc:** good → better → best; bad → worse → worst; little → less → least; much/many → more → most; far → further → furthest.
""",
        "questions": [
            ("She is as ______ as her brother.", "tall", ["taller", "tallest", "more tall"],
             "So sánh bằng: as + adj nguyên mẫu + as."),
            ("This book is ______ than the other one.", "more interesting", ["most interesting", "interestinger", "interesting"],
             "Tính từ dài → more + adj + than."),
            ("She is the ______ student in her class.", "tallest", ["taller", "more tall", "tall"],
             "So sánh nhất của tính từ ngắn: the + adj-est."),
            ("This is the ______ book I've ever read.", "most interesting", ["more interesting", "interestingest", "interesting"],
             "So sánh nhất của tính từ dài: the most + adj."),
            ("His English is ______ than mine.", "better", ["good", "best", "well"],
             "good → better → best."),
            ("That was the ______ day of my life.", "worst", ["worse", "badest", "bad"],
             "bad → worse → worst."),
            ("Do you need any ______ information about the course?", "further", ["far", "farther", "furthest"],
             "far → further (thêm, bổ sung) → furthest."),
            ("He spends ______ time on games than on studying.", "less", ["least", "little", "lesser"],
             "little → less → least; có 'than' nên dùng so sánh hơn."),
        ],
    },
    "agreement": {
        "title": "5. Sự hòa hợp chủ ngữ - động từ",
        "theory": """
**Chủ ngữ số ít → V số ít:** danh từ chỉ 1; danh từ không đếm được (water); news, economics, politics, maths, furniture, advice, information, equipment; **The number of** + N số nhiều; much/little/a great deal of + N không đếm được; **One of the** + N số nhiều; every/each + N; any/no/some + body/thing; V-ing/to V đứng đầu câu.

**Chủ ngữ số nhiều → V số nhiều:** danh từ từ 2 trở lên; people; both A and B; **A number of** + N số nhiều; the + adj (the rich); few, a few, many, several, a variety of + N số nhiều.

**Either A or B / Neither A nor B:** chia động từ theo B.
""",
        "questions": [
            ("The number of applicants ______ impressive.", "is", ["are", "were", "have been"],
             "The number of + N số nhiều → động từ số ít."),
            ("A number of books ______ on the shelf.", "are", ["is", "was", "has"],
             "A number of + N số nhiều → động từ số nhiều."),
            ("The news ______ on at 6 PM.", "is", ["are", "were", "have"],
             "news là danh từ không đếm được → số ít."),
            ("Either the teacher or the students ______ responsible.", "are", ["is", "was", "has"],
             "Either A or B → chia theo B (the students)."),
            ("Each book ______ on the shelf.", "is", ["are", "were", "have been"],
             "Each + N số ít → động từ số ít."),
            ("Both the cat and the dog ______ outside.", "are", ["is", "was", "has"],
             "Both A and B → số nhiều."),
            ("Swimming ______ fun.", "is", ["are", "were", "have"],
             "V-ing làm chủ ngữ → số ít."),
            ("One of the books ______ missing.", "is", ["are", "were", "have been"],
             "One of the + N số nhiều → động từ số ít."),
            ("The rich ______ a responsibility to help the poor.", "have", ["has", "is", "was"],
             "The + adj chỉ nhóm người → số nhiều."),
            ("Much water ______ needed for the experiment.", "is", ["are", "were", "have been"],
             "Much + N không đếm được → số ít."),
        ],
    },
    "relative": {
        "title": "6. Mệnh đề quan hệ",
        "theory": """
- **who** (người, chủ ngữ), **whom** (người, tân ngữ), **whose** (sở hữu), **which** (vật; cũng thay cho cả mệnh đề trước dấu phẩy), **that** (thay who/whom/which; dùng sau so sánh nhất, hỗn hợp người + vật; không đứng sau giới từ hoặc dấu phẩy).
- **when** (= on/at/in which), **where** (= on/at/in which), **why** (= for which, sau *the reason*).
- **Rút gọn:** chủ động → V-ing (*The boy playing football...*); bị động → V3/ed (*The book written by...*); to V (*homework to finish*). Bỏ đại từ quan hệ và be.
- **-ever:** whatever, wherever, whenever, whoever, whichever, however + adj (= bất cứ...).
""",
        "questions": [
            ("The man ______ is talking is my teacher.", "who", ["which", "whose", "whom"],
             "Người làm chủ ngữ → who."),
            ("The boy ______ father is a doctor is my friend.", "whose", ["who", "whom", "which"],
             "Sở hữu → whose + N."),
            ("The book ______ is on the table is mine.", "which", ["who", "whom", "whose"],
             "Vật làm chủ ngữ → which."),
            ("This is the best movie ______ I have ever seen.", "that", ["which", "who", "whose"],
             "Sau so sánh nhất thường dùng that."),
            ("She gave me a book, ______ is very interesting.", "which", ["that", "who", "whom"],
             "Mệnh đề không xác định (có dấu phẩy) không dùng that."),
            ("The boy ______ football is my brother.", "playing", ["played", "plays", "play"],
             "Rút gọn chủ động bằng V-ing."),
            ("The book ______ by J.K. Rowling is very popular.", "written", ["writing", "wrote", "write"],
             "Rút gọn bị động bằng V3/ed."),
            ("I will study English ______ I have free time.", "whenever", ["whoever", "whatever", "wherever"],
             "whenever = bất cứ khi nào."),
            ("That is the reason ______ I was late.", "why", ["where", "when", "who"],
             "the reason + why (= for which)."),
            ("The town ______ I was born is small.", "where", ["when", "who", "whose"],
             "Nơi chốn → where (= in which)."),
        ],
    },
    "passive": {
        "title": "7. Câu bị động",
        "theory": """
| Thì | Công thức | Ví dụ |
|---|---|---|
| Hiện tại đơn | am/is/are + V3/ed | The book is read by Mary. |
| Quá khứ đơn | was/were + V3/ed | The book was read by Mary. |
| Hiện tại tiếp diễn | am/is/are + being + V3/ed | The book is being read by Mary. |
| Quá khứ tiếp diễn | was/were + being + V3/ed | The book was being read by Mary. |
| Hiện tại hoàn thành | have/has + been + V3/ed | The book has been read by Mary. |
| Tương lai đơn | will + be + V3/ed | The book will be read by Mary. |
| Modal verbs | can/must/should + be + V3/ed | The book can be read by Mary. |
""",
        "questions": [
            ("The book ______ by Mary every week.", "is read", ["reads", "is reading", "has read"],
             "Hiện tại đơn bị động: am/is/are + V3."),
            ("The book ______ by Mary yesterday.", "was read", ["is read", "has been read", "was reading"],
             "Quá khứ đơn bị động: was/were + V3."),
            ("The report ______ now by the manager.", "is being written", ["is written", "was being written", "has written"],
             "'now' → Hiện tại tiếp diễn bị động: is being + V3."),
            ("The project ______ by the team already.", "has been completed", ["has completed", "was completing", "is completed"],
             "Hiện tại hoàn thành bị động: has been + V3."),
            ("The meeting ______ next Monday.", "will be held", ["will hold", "holds", "has held"],
             "Tương lai đơn bị động: will be + V3."),
            ("The documents must ______ before Friday.", "be signed", ["sign", "signing", "be signing"],
             "Modal + be + V3."),
            ("The room ______ when I arrived.", "was being cleaned", ["cleaned", "is cleaned", "has cleaned"],
             "Quá khứ tiếp diễn bị động: was/were being + V3."),
            ("English ______ all over the world.", "is spoken", ["speaks", "is speaking", "spoke"],
             "Chủ ngữ là vật, chịu tác động → bị động."),
        ],
    },
    "conj_prep": {
        "title": "8. Liên từ & giới từ",
        "theory": """
- because / as / since + **mệnh đề**; because of / due to + **cụm N**.
- although / even though / though + **S + V**; despite / in spite of + **N / V-ing**.
- therefore / hence + S + V (do đó); however / nevertheless / nonetheless, S + V (tuy nhiên).
- in case + S + V; in case of + N; regarding / in regards to + N.
- not only ... but also; either ... or; neither ... nor; both ... and; whether A or B.
- **Giới từ thời gian:** at + giờ; on + thứ/ngày; in + tháng/năm. **Nơi chốn:** at + địa điểm; on (trên); in (trong).
""",
        "questions": [
            ("______ it was raining, we went out.", "Although", ["Despite", "Because of", "In spite of"],
             "Sau Although là mệnh đề (S + V)."),
            ("______ the rain, we went out.", "Despite", ["Although", "Because", "Though"],
             "Sau Despite là cụm danh từ."),
            ("The flight was delayed ______ the bad weather.", "because of", ["because", "although", "so"],
             "because of + cụm danh từ."),
            ("She was late ______ she missed the bus.", "because", ["because of", "despite", "therefore"],
             "because + mệnh đề."),
            ("He studied hard; ______, he passed the exam.", "therefore", ["however", "although", "despite"],
             "therefore = do đó (kết quả)."),
            ("He is rich; ______, he isn't happy.", "however", ["therefore", "because", "since"],
             "however = tuy nhiên (tương phản)."),
            ("I will meet you ______ 9 a.m. ______ Monday.", "at ... on", ["in ... at", "on ... in", "at ... in"],
             "at + giờ; on + thứ."),
            ("Not only the manager ______ also the staff attended.", "but", ["and", "or", "nor"],
             "not only ... but also ..."),
            ("Take an umbrella ______ it rains.", "in case", ["in case of", "despite", "because of"],
             "in case + S + V (phòng khi)."),
            ("Neither John ______ Mary came to the party.", "nor", ["or", "and", "but"],
             "neither ... nor ..."),
        ],
    },
    "conditionals": {
        "title": "9. Câu điều kiện",
        "theory": """
| Loại | Công thức | Dùng khi | Ví dụ |
|---|---|---|---|
| 0 | If + S + V(s/es), S + V(s/es) | Sự thật hiển nhiên | If you heat ice, it melts. |
| 1 | If + S + V(s/es), S + will + V | Có thể xảy ra ở hiện tại/tương lai | If it rains tomorrow, we will cancel the picnic. |
| 2 | If + S + V2/ed (be → were), S + would + V | Không có thật ở hiện tại | If I were rich, I would travel around the world. |
| 3 | If + S + had + V3/ed, S + would have + V3/ed | Không có thật trong quá khứ | If she had studied harder, she would have passed the exam. |
""",
        "questions": [
            ("If you heat ice, it ______.", "melts", ["will melt", "would melt", "melted"],
             "Loại 0: sự thật hiển nhiên."),
            ("If it rains tomorrow, we ______ the picnic.", "will cancel", ["cancel", "would cancel", "had cancelled"],
             "Loại 1: If + hiện tại đơn, will + V."),
            ("If I ______ rich, I would travel around the world.", "were", ["am", "will be", "had been"],
             "Loại 2: be → were."),
            ("If she had studied harder, she ______ the exam.", "would have passed", ["would pass", "will pass", "passed"],
             "Loại 3: would have + V3."),
            ("If I had more time, I ______ another language.", "would learn", ["will learn", "learn", "would have learned"],
             "Loại 2: would + V."),
            ("If he ______ the bus, he would have arrived on time.", "had caught", ["caught", "catches", "would catch"],
             "Loại 3: had + V3 ở mệnh đề If."),
            ("What would you do if you ______ the lottery?", "won", ["win", "will win", "had won"],
             "Loại 2: If + quá khứ đơn."),
            ("If you ______ the instructions carefully, you won't make mistakes.", "read", ["will read", "would read", "had read"],
             "Loại 1: mệnh đề If dùng hiện tại đơn, không dùng will."),
        ],
    },
    "pronouns": {
        "title": "10. Đại từ",
        "theory": """
| Chủ ngữ | Tân ngữ | Tính từ sở hữu | Đại từ sở hữu | Phản thân |
|---|---|---|---|---|
| I | me | my | mine | myself |
| you | you | your | yours | yourself/yourselves |
| he/she/it | him/her/it | his/her/its | his/hers | himself/herself/itself |
| we | us | our | ours | ourselves |
| they | them | their | theirs | themselves |

- **this/these** (gần), **that/those** (xa).
- **another** + N số ít; **other** + N số nhiều/không đếm được; **others** = other + N số nhiều; **the other** = cái còn lại (xác định); **the others** = the other + N số nhiều.
""",
        "questions": [
            ("This is my book. It's ______.", "mine", ["me", "my", "myself"],
             "Đại từ sở hữu không cần danh từ theo sau."),
            ("She cut ______ while cooking.", "herself", ["her", "hers", "she"],
             "Chủ ngữ và tân ngữ cùng một người → đại từ phản thân."),
            ("Do you have ______ pen? This one doesn't work.", "another", ["other", "others", "the others"],
             "another + N số ít (một cái khác)."),
            ("He loves talking with ______.", "others", ["other", "another", "the other"],
             "others = other + N số nhiều, đứng một mình."),
            ("______ are my pens.", "These", ["This", "That", "It"],
             "Số nhiều, ở gần → These."),
            ("I made this cake ______.", "by myself", ["by me", "myself by", "me"],
             "by + đại từ phản thân = tự mình."),
            ("My phone is broken. Can I use ______?", "yours", ["you", "your", "yourself"],
             "Đại từ sở hữu thay cho 'your phone'."),
            ("Two students came. One was from Hanoi and ______ was from Hue.", "the other", ["another", "other", "others"],
             "Hai người, một người đã nêu → the other (người còn lại)."),
            ("Their house is bigger than ______.", "ours", ["we", "our", "us"],
             "Đại từ sở hữu thay cho 'our house'."),
        ],
    },
    "collocations": {
        "title": "11. Collocations (TOEIC)",
        "theory": """
- **make:** make a decision / an effort / a mistake. **take:** take a break / action / responsibility. **do:** do research / business / a favor.
- **have:** have a meeting / an appointment / a conversation. **give:** give a presentation / a speech / advice. **hold:** hold a meeting / a position / a conference.
- **business:** business trip, business opportunity, business strategy. **customer:** customer service, customer satisfaction, customer support. **contract:** sign / negotiate / terminate a contract. **market:** market share, market demand, market research. **position:** apply for / accept / hold a position.
- **Tính từ:** high quality / demand / cost; low price / income / risk; strong demand / performance / commitment; heavy traffic / workload / rain; strict rules / regulations / policy.
- **Cụm danh từ:** application form, assembly line, company policy, information desk, membership fee, work schedule, sales department, sales target, savings account, performance evaluation.
""",
        "questions": [
            ("The manager decided to ______ a meeting to discuss the new policy.", "hold", ["do", "make", "take"],
             "hold a meeting."),
            ("The company is planning to expand its ______ share next year.", "market", ["customer", "sales", "stock"],
             "market share."),
            ("The company has a ______ policy regarding late payments.", "strict", ["high", "low", "strong"],
             "strict policy."),
            ("Employees must ______ responsibility for their own work.", "take", ["make", "do", "have"],
             "take responsibility."),
            ("She will ______ a presentation at the conference.", "give", ["do", "make", "take"],
             "give a presentation."),
            ("We need to ______ research before launching the product.", "do", ["make", "take", "give"],
             "do research."),
            ("I was late because of ______ traffic.", "heavy", ["strong", "high", "big"],
             "heavy traffic."),
            ("Customer ______ is our top priority.", "satisfaction", ["satisfy", "satisfied", "satisfactory"],
             "customer satisfaction (danh từ)."),
            ("You should ______ an effort to arrive on time.", "make", ["do", "give", "hold"],
             "make an effort."),
            ("Please fill out the ______ form and return it to the information desk.", "application", ["applying", "applicant", "applied"],
             "application form (cụm danh từ)."),
        ],
    },
}


def _build_grammar_bank():
    bank = {}
    for key, topic in GRAMMAR.items():
        items = []
        for i, (q, correct, wrongs, exp) in enumerate(topic["questions"]):
            items.append({
                "id": f"{key}-{i}", "q": q, "answer": correct,
                "options": [correct] + list(wrongs), "exp": exp, "topic": key,
            })
        bank[key] = items
    return bank


GRAMMAR_BANK = _build_grammar_bank()


# =========================================================
# 3. DỮ LIỆU: WRITING
# =========================================================

WRITING_TRANSLATION = [
    {"id": "wt1", "level": "A2", "topic": "Hiện tại đơn",
     "vi": "Tôi thường đi làm bằng xe máy.",
     "answers": ["I usually go to work by motorbike."],
     "exp": "S + V(s/es). 'usually' đứng trước động từ thường. 'by motorbike' chỉ phương tiện."},
    {"id": "wt2", "level": "A2", "topic": "Hiện tại tiếp diễn",
     "vi": "Bây giờ họ đang học trong thư viện.",
     "answers": ["They are studying in the library now.", "Now they are studying in the library.",
                 "They are studying in the library right now."],
     "exp": "S + am/is/are + V-ing; 'now' là dấu hiệu nhận biết."},
    {"id": "wt3", "level": "A2", "topic": "Quá khứ đơn",
     "vi": "Tôi đã đến thăm ông bà cách đây ba ngày.",
     "answers": ["I visited my grandparents three days ago.", "I visited my grandparents 3 days ago."],
     "exp": "'ago' → Quá khứ đơn: S + V2/ed."},
    {"id": "wt4", "level": "B1", "topic": "Quá khứ tiếp diễn",
     "vi": "Tôi đang tắm thì chuông cửa reo.",
     "answers": ["I was taking a shower when the doorbell rang.",
                 "I was having a shower when the doorbell rang."],
     "exp": "Hành động đang diễn ra (was + V-ing) bị hành động khác (rang) cắt ngang."},
    {"id": "wt5", "level": "B1", "topic": "Hiện tại hoàn thành",
     "vi": "Tôi đã học tiếng Anh được ba năm.",
     "answers": ["I have studied English for three years.", "I have been studying English for three years.",
                 "I have learned English for three years.", "I have learnt English for three years."],
     "exp": "S + have/has + V3/ed. For + khoảng thời gian; since + mốc thời gian."},
    {"id": "wt6", "level": "B1", "topic": "Quá khứ hoàn thành",
     "vi": "Cô ấy nhận ra rằng cô ấy đã để quên điện thoại ở nhà.",
     "answers": ["She realized that she had left her phone at home.",
                 "She realised that she had left her phone at home.",
                 "She realized she had left her phone at home."],
     "exp": "'had left' xảy ra trước 'realized' → Quá khứ hoàn thành."},
    {"id": "wt7", "level": "B1", "topic": "Câu bị động",
     "vi": "Cuốn sách này được viết bởi một tác giả nổi tiếng.",
     "answers": ["This book was written by a famous author.", "This book is written by a famous author."],
     "exp": "Bị động: be + V3/ed (+ by + tác nhân)."},
    {"id": "wt8", "level": "B1", "topic": "So sánh hơn",
     "vi": "Cô ấy cao hơn chị gái của cô ấy.",
     "answers": ["She is taller than her sister."],
     "exp": "Tính từ ngắn: adj-er + than."},
    {"id": "wt9", "level": "B1", "topic": "V-ing sau giới từ",
     "vi": "Tôi rất mong được gặp bạn.",
     "answers": ["I look forward to seeing you.", "I am looking forward to seeing you.",
                 "I'm looking forward to seeing you."],
     "exp": "look forward to + V-ing (to là giới từ)."},
    {"id": "wt10", "level": "B1", "topic": "Be used to",
     "vi": "Tôi đã quen với việc dậy sớm.",
     "answers": ["I am used to getting up early.", "I am used to waking up early.",
                 "I'm used to getting up early.", "I'm used to waking up early.",
                 "I am used to getting up early."],
     "exp": "be used to + V-ing = quen với việc..."},
    {"id": "wt11", "level": "B2", "topic": "Điều kiện loại 2",
     "vi": "Nếu tôi có nhiều thời gian hơn, tôi sẽ học thêm một ngoại ngữ.",
     "answers": ["If I had more time, I would learn another foreign language.",
                 "If I had more time, I would learn another language."],
     "exp": "If + S + V2/ed, S + would + V: giả định không có thật ở hiện tại."},
    {"id": "wt12", "level": "B2", "topic": "Điều kiện loại 3",
     "vi": "Nếu cô ấy học chăm chỉ hơn, cô ấy đã đậu kỳ thi.",
     "answers": ["If she had studied harder, she would have passed the exam."],
     "exp": "If + S + had + V3/ed, S + would have + V3/ed."},
    {"id": "wt13", "level": "B2", "topic": "Mệnh đề quan hệ",
     "vi": "Người đàn ông đang nói chuyện kia là giáo viên của tôi.",
     "answers": ["The man who is talking is my teacher.", "The man talking is my teacher.",
                 "That man who is talking is my teacher."],
     "exp": "Người làm chủ ngữ → who; có thể rút gọn bằng V-ing."},
    {"id": "wt14", "level": "B2", "topic": "Despite / Although",
     "vi": "Mặc dù trời mưa, chúng tôi vẫn ra ngoài.",
     "answers": ["Despite the rain, we went out.", "Although it was raining, we went out.",
                 "In spite of the rain, we went out.",
                 "Despite the fact that it was raining, we went out."],
     "exp": "Although + mệnh đề; Despite / In spite of + N/V-ing."},
]

WRITING_TRANSFORM = [
    {"id": "wf1", "level": "B1", "original": "Although it was raining, we went out.",
     "instruction": "Viết lại câu với từ gợi ý: DESPITE",
     "answers": ["Despite the rain, we went out.", "Despite the fact that it was raining, we went out.",
                 "In spite of the rain, we went out."],
     "exp": "Despite + cụm danh từ (the rain) hoặc Despite the fact that + mệnh đề."},
    {"id": "wf2", "level": "B1", "original": "They built this bridge in 1990.",
     "instruction": "Viết lại câu ở dạng BỊ ĐỘNG",
     "answers": ["This bridge was built in 1990.", "This bridge was built by them in 1990."],
     "exp": "Quá khứ đơn bị động: was/were + V3/ed."},
    {"id": "wf3", "level": "B1", "original": "My brother is older than I am.",
     "instruction": "Viết lại câu bắt đầu bằng 'I am' với từ: YOUNGER",
     "answers": ["I am younger than my brother."],
     "exp": "Đổi chiều so sánh: older ↔ younger."},
    {"id": "wf4", "level": "B1", "original": "It is too cold to go swimming.",
     "instruction": "Viết lại câu với từ: ENOUGH",
     "answers": ["It isn't warm enough to go swimming.", "It is not warm enough to go swimming."],
     "exp": "too + adj + to V ↔ not + adj (trái nghĩa) + enough + to V."},
    {"id": "wf5", "level": "B2", "original": "Because of the heavy traffic, we were late.",
     "instruction": "Viết lại câu với: BECAUSE",
     "answers": ["Because there was heavy traffic, we were late.",
                 "We were late because there was heavy traffic.",
                 "Because the traffic was heavy, we were late.",
                 "We were late because the traffic was heavy."],
     "exp": "Because of + cụm N → Because + mệnh đề."},
    {"id": "wf6", "level": "B2", "original": "I don't have enough money, so I can't buy the car.",
     "instruction": "Viết lại bằng câu điều kiện loại 2",
     "answers": ["If I had enough money, I could buy the car.", "If I had enough money, I would buy the car."],
     "exp": "Điều kiện không có thật ở hiện tại: If + V2/ed, would/could + V."},
    {"id": "wf7", "level": "B2", "original": "The woman who lives next to my apartment is my aunt.",
     "instruction": "Rút gọn mệnh đề quan hệ",
     "answers": ["The woman living next to my apartment is my aunt."],
     "exp": "Mệnh đề chủ động: bỏ who, V → V-ing."},
    {"id": "wf8", "level": "B2", "original": "He started learning English five years ago.",
     "instruction": "Viết lại câu với: FOR (hiện tại hoàn thành)",
     "answers": ["He has learned English for five years.", "He has been learning English for five years.",
                 "He has studied English for five years.", "He has learnt English for five years."],
     "exp": "Quá khứ đơn + ago → have/has + V3 + for + khoảng thời gian."},
]

WRITING_FREE = [
    {"id": "wp1", "title": "Email: báo vắng mặt cuộc họp", "level": "A2", "min": 35, "max": 100,
     "prompt": "You cannot attend a meeting tomorrow. Write an email to your manager (35-100 words). "
               "Explain why you cannot attend, apologize for the inconvenience, and suggest another meeting time."},
    {"id": "wp2", "title": "Email: khiếu nại giao hàng chậm", "level": "B1", "min": 60, "max": 130,
     "prompt": "Your order was delivered two weeks late. Write an email to the delivery company. "
               "Describe the problem, say how it affected you, and ask for a solution."},
    {"id": "wp3", "title": "Đoạn văn: làm việc ở nhà hay văn phòng", "level": "B1", "min": 80, "max": 160,
     "prompt": "Do you prefer working from home or in an office? Write a paragraph and give reasons and examples."},
    {"id": "wp4", "title": "Mô tả biểu đồ (IELTS Task 1)", "level": "B2", "min": 80, "max": 160, "chart": True,
     "prompt": "The chart shows the number of students attending English courses from 2022 to 2025. "
               "Summarise the information by selecting and reporting the main features, and make comparisons where relevant."},
    {"id": "wp5", "title": "Bài luận ý kiến (Opinion essay)", "level": "B2", "min": 150, "max": 320,
     "prompt": "Some people believe that technology makes life better. To what extent do you agree or disagree? "
               "Give reasons and relevant examples."},
    {"id": "wp6", "title": "Tóm tắt đoạn văn (≤ 45 từ)", "level": "B1", "min": 20, "max": 45,
     "source": "Regular exercise is important for maintaining good health. It can improve physical fitness, "
               "reduce stress and support better sleep. People do not need to participate in difficult activities "
               "to benefit from exercise. Walking, cycling and swimming are simple ways to stay active. "
               "In addition, regular physical activity can improve concentration and productivity. However, "
               "people should choose activities that match their abilities and maintain a balanced routine.",
     "prompt": "Summarise the passage below in your own words (maximum 45 words)."},
]


# =========================================================
# 4. DỮ LIỆU: LISTENING
# =========================================================

LISTENING = [
    {
        "id": "l1", "title": "Planning a Weekend Trip", "level": "A2",
        "script": "Hello, everyone. We are planning a weekend trip to the beach. "
                  "We will leave on Saturday morning at seven o'clock. The journey will take approximately two hours. "
                  "Please bring your swimming clothes, a hat and some sunscreen. "
                  "We will have lunch at a local restaurant near the beach. We expect to return home at six o'clock in the evening.",
        "mcq": [
            ("When will the group leave?", "Saturday morning", ["Friday morning", "Saturday afternoon", "Sunday morning"]),
            ("How long will the journey take?", "Two hours", ["One hour", "Three hours", "Four hours"]),
            ("Where will they have lunch?", "At a local restaurant", ["At a hotel", "At home", "At the bus station"]),
            ("What should people bring?", "Swimming clothes, a hat and sunscreen",
             ["Warm jackets and gloves", "A laptop and a charger", "Food and drinks for lunch"]),
        ],
        "gaps": [
            ("The group will leave on ______ morning.", ["saturday"]),
            ("The journey will take approximately ______ hours.", ["two", "2"]),
            ("They expect to return home at ______ o'clock.", ["six", "6"]),
        ],
        "tfn": [
            ("The group will leave on Saturday morning.", "True"),
            ("The journey will take five hours.", "False"),
            ("The group will visit a museum.", "Not Given"),
        ],
    },
    {
        "id": "l2", "title": "The Importance of Time Management", "level": "B1",
        "script": "Time management is an important skill for students and employees. "
                  "People who organize their schedules carefully are often more productive. "
                  "One useful method is to create a list of tasks and arrange them according to their importance. "
                  "It is also necessary to take short breaks. Working continuously for many hours may reduce concentration. "
                  "A balanced schedule can help people achieve their goals without unnecessary stress.",
        "mcq": [
            ("What is the main topic?", "Managing time effectively",
             ["Learning a new language", "Finding a new job", "Improving physical health"]),
            ("What should people do with their tasks?", "Arrange them by importance",
             ["Ignore difficult tasks", "Complete them randomly", "Avoid making lists"]),
            ("Why should people take short breaks?", "To keep their concentration",
             ["To finish work faster", "To avoid making lists", "To change their goals"]),
        ],
        "gaps": [
            ("People should organize their ______ carefully.", ["schedules", "schedule"]),
            ("Short breaks can help maintain ______.", ["concentration"]),
            ("A good method is to create a list of ______.", ["tasks"]),
        ],
        "tfn": [
            ("People who organize their schedules carefully are often more productive.", "True"),
            ("The speaker says people should avoid taking breaks.", "False"),
            ("The speaker recommends a particular mobile application.", "Not Given"),
        ],
    },
    {
        "id": "l3", "title": "A Phone Call About a Meeting (TOEIC style)", "level": "B1",
        "script": "Hi Anna, this is Mark from the sales department. I'm calling about tomorrow's meeting. "
                  "Unfortunately, I have to attend a training session at ten o'clock, so I can't join you. "
                  "Could we move the meeting to Thursday afternoon at two o'clock? "
                  "If that works for you, I will send the new agenda by email this evening. "
                  "Please let me know as soon as possible. Thank you.",
        "mcq": [
            ("Why is Mark calling?", "To change the time of a meeting",
             ["To cancel a training session", "To ask for a new agenda", "To apply for a position"]),
            ("Why can't Mark attend tomorrow's meeting?", "He has a training session",
             ["He is on a business trip", "He is ill", "He has a client visit"]),
            ("What time does Mark propose?", "Thursday afternoon at two",
             ["Friday morning at ten", "Thursday morning at ten", "Wednesday afternoon at two"]),
            ("How will Mark send the new agenda?", "By email", ["By post", "By phone", "In person"]),
        ],
        "gaps": [
            ("Mark works in the ______ department.", ["sales"]),
            ("He has to attend a ______ session.", ["training"]),
            ("He will send the new agenda ______ this evening.", ["by email", "email"]),
        ],
        "tfn": [
            ("Mark is calling about tomorrow's meeting.", "True"),
            ("Mark suggests meeting on Friday morning.", "False"),
            ("Anna has already agreed to the new time.", "Not Given"),
        ],
    },
    {
        "id": "l4", "title": "A Train Announcement", "level": "B2",
        "script": "Attention, all passengers. The nine-thirty train to Hanoi has been delayed by forty minutes "
                  "because of heavy rain near the central station. We apologize for the inconvenience. "
                  "Passengers who wish to change their tickets should go to the information desk on platform two. "
                  "Refreshments are available in the waiting hall, and the next announcement will be made at ten o'clock.",
        "mcq": [
            ("Why is the train delayed?", "Because of heavy rain",
             ["Because of a technical problem", "Because of a strike", "Because of a staff shortage"]),
            ("How long is the delay?", "Forty minutes", ["Fourteen minutes", "Thirty minutes", "Sixty minutes"]),
            ("Where can passengers change their tickets?", "At the information desk on platform two",
             ["At the ticket machine", "In the waiting hall", "At the central station entrance"]),
            ("When will the next announcement be made?", "At ten o'clock",
             ["At nine-thirty", "At eleven o'clock", "In forty minutes"]),
        ],
        "gaps": [
            ("The nine-thirty train is delayed by ______ minutes.", ["forty", "40"]),
            ("The delay is caused by heavy ______.", ["rain"]),
            ("Passengers can get refreshments in the ______ hall.", ["waiting"]),
        ],
        "tfn": [
            ("The train to Hanoi will leave on time.", "False"),
            ("Tickets can be changed at the information desk.", "True"),
            ("The railway company will refund all tickets.", "Not Given"),
        ],
    },
]

LISTENING_MODES = {"mcq": "Trắc nghiệm", "gap": "Điền khuyết", "dict": "Chép chính tả", "tfn": "True/False/Not Given"}


# =========================================================
# 5. DỮ LIỆU: READING
# =========================================================

READING = [
    {
        "id": "r1", "title": "The Benefits of Learning a Foreign Language", "level": "B1",
        "text": "Learning a foreign language offers many benefits in modern society. It allows people to communicate "
                "with individuals from different cultures and creates opportunities for international cooperation.\n\n"
                "In addition, language learning can improve memory and problem-solving skills. Students who learn another "
                "language often become more aware of cultural differences and develop better communication abilities.\n\n"
                "However, learning a language requires patience and regular practice. Watching videos, reading books and "
                "speaking with others can help learners improve their skills over time.",
        "mcq": [
            ("What is the main idea of the passage?", "The benefits and challenges of learning languages",
             ["The history of foreign languages", "The cost of studying abroad", "The importance of technology"],
             "Bài đọc nêu lợi ích và yêu cầu (kiên nhẫn, luyện tập) của việc học ngoại ngữ."),
            ("According to the passage, language learning can improve:", "Memory and problem-solving skills",
             ["Driving skills", "Physical strength", "Cooking abilities"],
             "Đoạn 2 nói trực tiếp đến trí nhớ và kỹ năng giải quyết vấn đề."),
            ("What does learning a language require?", "Patience and regular practice",
             ["A lot of money", "Living abroad", "Expensive software"],
             "Đoạn 3: 'requires patience and regular practice'."),
        ],
        "tfn": [
            ("Learning a foreign language can improve memory.", "True", "Đoạn 2."),
            ("Language learning requires no regular practice.", "False", "Đoạn 3 nói cần luyện tập thường xuyên."),
            ("Every language learner studies abroad.", "Not Given", "Bài không đề cập."),
        ],
        "vocab": [
            ("patience", "sự kiên nhẫn", ["sự tức giận", "sự giàu có", "sự tự tin"], "patience = sự kiên nhẫn."),
            ("cooperation", "sự hợp tác", ["sự cạnh tranh", "sự phát triển", "sự giao thông"], "cooperation = sự hợp tác."),
        ],
    },
    {
        "id": "r2", "title": "Technology in the Workplace", "level": "B2",
        "text": "Technology has transformed the modern workplace. Many organizations now use digital systems to manage "
                "information, communicate with customers and improve productivity.\n\n"
                "Remote working has become more common because employees can perform many tasks from different locations. "
                "This flexibility may improve work-life balance, although it can also create communication challenges.\n\n"
                "Companies need to invest in employee training to ensure that workers can use new technologies effectively. "
                "Digital transformation is not only about buying software; it also requires changes in management and "
                "organizational culture.",
        "mcq": [
            ("What is the passage mainly about?", "How technology changes the workplace",
             ["The history of computers", "The disadvantages of education", "The future of transportation"],
             "Toàn bài phân tích tác động của công nghệ đến nơi làm việc."),
            ("What challenge can remote working create?", "Communication problems",
             ["Higher transport costs", "Less access to computers", "More office space"],
             "Đoạn 2: 'communication challenges'."),
            ("What does digital transformation also require?", "Changes in management and organizational culture",
             ["Only buying new software", "Fewer employees", "Shorter working hours"],
             "Đoạn 3: 'not only about buying software; it also requires changes...'."),
        ],
        "tfn": [
            ("Remote working may improve work-life balance.", "True", "Đoạn 2: 'may improve'."),
            ("Companies do not need to train their employees.", "False", "Đoạn 3 nói cần đầu tư đào tạo."),
            ("All employees now work remotely.", "Not Given", "Bài chỉ nói remote working 'more common'."),
        ],
        "vocab": [
            ("flexibility", "sự linh hoạt", ["sự cứng nhắc", "sự chậm trễ", "sự nghiêm khắc"], "flexibility = sự linh hoạt."),
            ("productivity", "năng suất", ["sự an toàn", "chi phí", "sự giao tiếp"], "productivity = năng suất."),
        ],
    },
    {
        "id": "r3", "title": "Staff Memo: New Work Schedule (TOEIC style)", "level": "B1",
        "text": "To: All staff\nFrom: Human Resources\nSubject: New work schedule\n\n"
                "Starting on 1 March, our office hours will change. The office will open at 8:30 a.m. and close at 5:30 p.m. "
                "from Monday to Friday.\n\n"
                "Employees who wish to work from home one day a week must complete an application form and submit it to their "
                "manager by 15 February. Please note that attendance records will still be checked every month.\n\n"
                "If you have any questions, please visit the information desk or contact the HR department.",
        "mcq": [
            ("What is the purpose of the memo?", "To announce a new work schedule",
             ["To invite staff to a party", "To advertise a job", "To report sales results"],
             "Subject: New work schedule."),
            ("When must employees submit the application form?", "By 15 February",
             ["On 1 March", "By 5:30 p.m. on Friday", "Every month"],
             "Đoạn 2: submit it ... by 15 February."),
            ("Where can employees ask questions?", "At the information desk or the HR department",
             ["At the front gate", "Only by email to the manager", "At the sales department"],
             "Đoạn 3."),
        ],
        "tfn": [
            ("The office will close at 5:30 p.m.", "True", "Đoạn 1."),
            ("Employees can work from home every day.", "False", "Chỉ được một ngày mỗi tuần."),
            ("The company will pay for employees' home internet.", "Not Given", "Bài không đề cập."),
        ],
        "vocab": [
            ("attendance", "sự có mặt, điểm danh", ["sự vắng mặt", "sự nghỉ phép", "sự chậm trễ"], "attendance record = phiếu điểm danh."),
            ("submit", "nộp", ["mở", "hủy", "nhận"], "submit a form = nộp đơn."),
        ],
    },
    {
        "id": "r4", "title": "Renewable Energy: Promise and Challenges", "level": "B2",
        "text": "Many countries are investing in renewable energy to reduce pollution and depend less on fossil fuels. "
                "Solar and wind power have become cheaper over the last decade, which makes them attractive to both "
                "governments and private companies.\n\n"
                "However, renewable sources are not always reliable, because the sun does not shine at night and the wind "
                "does not blow constantly. For this reason, engineers are developing better batteries that can store energy "
                "for later use. Experts believe that a combination of different energy sources will provide the most "
                "sustainable solution.",
        "mcq": [
            ("What is the main idea of the passage?", "Renewable energy has advantages but also challenges",
             ["Fossil fuels are the best option", "Batteries are too expensive", "Wind power is unreliable everywhere"],
             "Bài nêu lợi ích (rẻ hơn, giảm ô nhiễm) và thách thức (không ổn định)."),
            ("Why are solar and wind power attractive?", "They have become cheaper",
             ["They never stop working", "They are very old technologies", "They need no investment"],
             "Đoạn 1: 'have become cheaper'."),
            ("What are engineers developing to solve the reliability problem?", "Better batteries",
             ["Larger power stations", "New fossil fuels", "Faster wind turbines"],
             "Đoạn 2: 'better batteries that can store energy'."),
        ],
        "tfn": [
            ("Solar and wind power have become cheaper in the last decade.", "True", "Đoạn 1."),
            ("Renewable energy is always reliable.", "False", "Đoạn 2: không phải lúc nào cũng ổn định."),
            ("Nuclear power is cheaper than solar power.", "Not Given", "Bài không đề cập."),
        ],
        "vocab": [
            ("reliable", "đáng tin cậy", ["đắt đỏ", "nguy hiểm", "cũ kỹ"], "reliable = đáng tin cậy, ổn định."),
            ("sustainable", "bền vững", ["tạm thời", "đắt tiền", "phổ biến"], "sustainable = bền vững."),
        ],
    },
]

READING_MODES = {"mcq": "Trắc nghiệm", "tfn": "True/False/Not Given", "vocab": "Từ vựng theo ngữ cảnh", "cloze": "Điền từ (Cloze)"}


# =========================================================
# 6. DỮ LIỆU: SPEAKING
# =========================================================

SPEAK_SENTENCES = [
    {"id": "s1", "level": "A2", "text": "I usually get up at six o'clock every morning."},
    {"id": "s2", "level": "A2", "text": "Could you tell me where the information desk is?"},
    {"id": "s3", "level": "A2", "text": "I have an appointment with my doctor tomorrow."},
    {"id": "s4", "level": "B1", "text": "I have lived in this city for more than five years."},
    {"id": "s5", "level": "B1", "text": "Learning a foreign language requires patience and regular practice."},
    {"id": "s6", "level": "B1", "text": "If it rains tomorrow, we will cancel the picnic."},
    {"id": "s7", "level": "B1", "text": "Would you mind opening the window, please?"},
    {"id": "s8", "level": "B2", "text": "The company decided to hold a meeting to discuss the new policy."},
    {"id": "s9", "level": "B2", "text": "Despite the heavy traffic, we arrived on time."},
    {"id": "s10", "level": "B2", "text": "Technology has transformed the way we communicate with customers."},
    {"id": "s11", "level": "C1", "text": "Sustainable development requires close cooperation between governments and businesses."},
    {"id": "s12", "level": "C1", "text": "Had she studied harder, she would have passed the examination."},
]

SPEAK_PROMPTS = [
    {"id": "p1", "level": "A2", "q": "Introduce yourself: your name, your job or studies, and your hobbies.",
     "hints": "I am ... / I work as ... / I study ... / In my free time, I like ..."},
    {"id": "p2", "level": "A2", "q": "Describe your daily routine.",
     "hints": "usually, first, then, after that, in the evening; Hiện tại đơn."},
    {"id": "p3", "level": "B1", "q": "Talk about a place you would like to visit and explain why.",
     "hints": "I would like to visit ... because ...; If I went there, I would ..."},
    {"id": "p4", "level": "B1", "q": "Do you prefer working from home or in an office? Why?",
     "hints": "I prefer ... because ...; On the one hand ... on the other hand ..."},
    {"id": "p5", "level": "B1", "q": "Describe your favorite meal and say when you usually eat it.",
     "hints": "It is made of ...; It tastes ...; I usually have it ..."},
    {"id": "p6", "level": "B2", "q": "Describe a time when you solved a difficult problem.",
     "hints": "Quá khứ đơn / quá khứ tiếp diễn / quá khứ hoàn thành; first, then, finally."},
    {"id": "p7", "level": "B2", "q": "Some people say technology makes life easier. Do you agree?",
     "hints": "In my opinion ...; Although ..., ...; For example, ...; However, ..."},
    {"id": "p8", "level": "C1", "q": "Discuss the advantages and disadvantages of studying abroad.",
     "hints": "Not only ... but also ...; Despite ...; Therefore, ...; In conclusion, ..."},
]

SCENARIOS = {
    "Phỏng vấn xin việc": "You are a friendly HR interviewer interviewing the learner for an office job.",
    "Nhà hàng": "You are a waiter in a restaurant. Take the learner's order and answer questions about the menu.",
    "Cuộc họp công sở (TOEIC)": "You are a colleague discussing a meeting schedule, deadlines and a new company policy.",
    "Sân bay / du lịch": "You are an airport check-in agent helping the learner with tickets, luggage and boarding.",
    "Trò chuyện tự do": "You are a friendly English conversation partner. Talk about everyday topics.",
}


# =========================================================
# 7. LƯU TRỮ NGƯỜI HỌC (tên + tiến độ)
# =========================================================

def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def user_file(name):
    clean = name.strip().lower()
    norm = unicodedata.normalize("NFKD", clean)
    ascii_name = "".join(c for c in norm if not unicodedata.combining(c)).replace("đ", "d")
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_name).strip("_")[:40] or "user"
    digest = hashlib.md5(clean.encode("utf-8")).hexdigest()[:8]
    return DATA_DIR / f"{slug}_{digest}.json"


def new_user(name, level):
    return normalize_user({"name": name, "level": level, "created": now_iso(), "last_active": now_iso()})


def normalize_user(d):
    d.setdefault("name", "Learner")
    d.setdefault("level", "B1")
    if d["level"] not in LEVELS:
        d["level"] = "B1"
    d.setdefault("created", now_iso())
    d.setdefault("last_active", now_iso())
    d.setdefault("last_menu", MENU_HOME)
    d.setdefault("history", [])
    comp = d.setdefault("completed", {})
    for s in SKILLS:
        comp.setdefault(s, [])
    d.setdefault("topic_stats", {})
    d.setdefault("notebook", [])
    return d


def load_user_file(path):
    return normalize_user(json.loads(Path(path).read_text(encoding="utf-8")))


def list_users():
    users = []
    try:
        for p in sorted(DATA_DIR.glob("*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                users.append((data.get("name", p.stem), data.get("last_active", "")))
            except Exception:
                continue
    except Exception:
        pass
    return users


def save_user():
    u = st.session_state.get("user")
    if not u:
        return
    u["last_active"] = now_iso()
    try:
        p = user_file(u["name"])
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(u, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(p)
    except Exception as e:  # ổ đĩa chỉ đọc, v.v.
        st.session_state["save_error"] = str(e)


def login(name, level):
    p = user_file(name)
    if p.exists():
        try:
            u = load_user_file(p)
            st.session_state["welcome_msg"] = f"Chào mừng trở lại, {u['name']}! Tiến độ của bạn đã được khôi phục."
        except Exception:
            u = new_user(name, level)
            st.session_state["welcome_msg"] = "Không đọc được hồ sơ cũ, đã tạo hồ sơ mới."
    else:
        u = new_user(name, level)
        st.session_state["welcome_msg"] = f"Xin chào {name}! Hồ sơ mới đã được tạo."
    st.session_state["user"] = u
    st.session_state["menu"] = u.get("last_menu", MENU_HOME) if u.get("last_menu") in MENUS else MENU_HOME
    save_user()


def logout():
    save_user()
    for k in list(st.session_state.keys()):
        del st.session_state[k]


def mark_done(skill, item_id):
    u = st.session_state["user"]
    if item_id and item_id not in u["completed"][skill]:
        u["completed"][skill].append(item_id)


def is_done(skill, item_id):
    return item_id in st.session_state["user"]["completed"].get(skill, [])


TOTALS = {
    "grammar": len(GRAMMAR),
    "writing": len(WRITING_TRANSLATION) + len(WRITING_TRANSFORM) + len(WRITING_FREE),
    "listening": len(LISTENING) * len(LISTENING_MODES),
    "reading": len(READING) * len(READING_MODES),
    "speaking": len(SPEAK_SENTENCES) + len(SPEAK_PROMPTS),
}


def completion(skill):
    u = st.session_state["user"]
    valid = set(u["completed"].get(skill, []))
    return len(valid), TOTALS[skill]


def overall_completion():
    done = sum(completion(s)[0] for s in SKILLS)
    total = sum(TOTALS.values())
    return done, total, (done / total if total else 0)


def compute_streak(history):
    days = {h.get("time", "")[:10] for h in history}
    d = date.today()
    if d.isoformat() not in days:
        d -= timedelta(days=1)
    streak = 0
    while d.isoformat() in days:
        streak += 1
        d -= timedelta(days=1)
    return streak


def record_result(skill, activity, score, total, item_id=None, pass_pct=70,
                  topic_results=None, wrong=None, right_ids=None):
    """Ghi kết quả, đánh dấu hoàn thành nếu đạt, cập nhật sổ lỗi sai và lưu file."""
    u = st.session_state["user"]
    pct = round(score / total * 100, 1) if total else 0.0
    u["history"].append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"), "skill": skill, "activity": activity,
        "score": round(score, 1), "total": total, "pct": pct,
    })
    if item_id and pct >= pass_pct:
        mark_done(skill, item_id)
    for topic, (c, t) in (topic_results or {}).items():
        ts = u["topic_stats"].setdefault(topic, [0, 0])
        ts[0] += c
        ts[1] += t
    nb = u["notebook"]
    if right_ids:
        u["notebook"] = nb = [x for x in nb if x["id"] not in set(right_ids)]
    for q in wrong or []:
        if q.get("id") and not any(x["id"] == q["id"] for x in nb):
            nb.append({"id": q["id"], "topic": q.get("topic", ""), "q": q["q"], "answer": q["answer"],
                       "options": q["options"], "exp": q.get("exp", ""), "date": datetime.now().strftime("%Y-%m-%d")})
    u["notebook"] = nb[-300:]
    save_user()
    return pct


def show_result(score, total):
    pct = round(score / total * 100, 1) if total else 0
    st.metric("Kết quả", f"{score:g}/{total}", f"{pct}%")
    if pct >= 85:
        st.success("Xuất sắc! Bạn đã nắm khá tốt nội dung.")
    elif pct >= 65:
        st.info("Khá tốt! Hãy xem lại các câu sai rồi luyện thêm.")
    else:
        st.warning("Bạn nên ôn lại phần lý thuyết và thử lại.")
    return pct


# =========================================================
# 8. TIỆN ÍCH VĂN BẢN
# =========================================================

def expand_contractions(s):
    s = s.replace("’", "'")
    for a, b in (("n't", " not"), ("'m", " am"), ("'re", " are"), ("'ve", " have"), ("'ll", " will")):
        s = s.replace(a, b)
    return s


def norm_sentence(s):
    s = expand_contractions(str(s).lower())
    s = re.sub(r"[^a-z0-9\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def similarity(a, b):
    return difflib.SequenceMatcher(None, norm_sentence(a), norm_sentence(b)).ratio()


def tokenize(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)*", str(text).lower().replace("’", "'"))


def word_count(text):
    return len(tokenize(text))


def diff_html(target, spoken):
    """So khớp từng từ giữa văn bản chuẩn và bài làm. Trả về (độ chính xác %, HTML)."""
    t, s = tokenize(target), tokenize(spoken)
    sm = difflib.SequenceMatcher(None, t, s, autojunk=False)
    parts, matched = [], 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            matched += i2 - i1
            parts += [f'<span class="ok">{w}</span>' for w in t[i1:i2]]
        elif tag == "delete":
            parts += [f'<span class="miss">{w}</span>' for w in t[i1:i2]]
        elif tag == "insert":
            parts += [f'<span class="extra">+{w}</span>' for w in s[j1:j2]]
        else:
            parts.append(f'<span class="wrong">{" ".join(t[i1:i2])}</span>'
                         f'<span class="said">({" ".join(s[j1:j2])})</span>')
    acc = matched / len(t) * 100 if t else 0.0
    return acc, " ".join(parts)


def show_diff(acc, html):
    st.markdown(f'<div class="diffbox">{html}</div>', unsafe_allow_html=True)
    st.caption("Xanh: đúng · Đỏ gạch chân: thiếu · Đỏ đậm + (xám): sai/khác · Cam (+): thừa")


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def parse_score10(text):
    if not text:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*/\s*10\b", text)
    if m:
        try:
            return max(0.0, min(10.0, float(m.group(1).replace(",", "."))))
        except ValueError:
            return None
    return None


def connectors_used(text):
    low = " " + norm_sentence(text) + " "
    return sorted({c for c in CONNECTORS if f" {c} " in low})


def basic_writing_check(text, min_w, max_w):
    """Đánh giá cơ bản không cần AI. Trả về (điểm trên 4, danh sách nhận xét)."""
    notes, pts = [], 0
    wc = word_count(text)
    if min_w <= wc <= max_w:
        pts += 1
        notes.append(f"✅ Số từ phù hợp ({wc} từ, yêu cầu {min_w}-{max_w}).")
    else:
        notes.append(f"⚠️ Số từ chưa phù hợp: {wc} (yêu cầu {min_w}-{max_w}).")
    used = connectors_used(text)
    if len(used) >= 2:
        pts += 1
        notes.append("✅ Có dùng từ nối: " + ", ".join(used[:8]) + ".")
    else:
        notes.append("⚠️ Hãy dùng thêm từ nối (because, although, however, therefore, in addition...).")
    sents = split_sentences(text)
    if len(sents) >= 3:
        pts += 1
        notes.append(f"✅ Bài có {len(sents)} câu.")
    else:
        notes.append("⚠️ Bài còn ít câu, hãy triển khai thêm ý.")
    if sents and all(s[:1].isupper() and s[-1:] in ".!?" for s in sents):
        pts += 1
        notes.append("✅ Câu viết hoa đầu câu và có dấu kết thúc.")
    else:
        notes.append("⚠️ Kiểm tra viết hoa đầu câu và dấu chấm cuối câu.")
    return pts, notes


# =========================================================
# 9. TÍCH HỢP AI: OpenAI (ChatGPT) · Google Gemini · Anthropic Claude
# =========================================================

PROVIDERS = {
    "openai": {"label": "OpenAI (ChatGPT)", "keys": ["OPENAI_API_KEY"], "model_secret": "OPENAI_MODEL",
               "model": "gpt-4o-mini"},
    "gemini": {"label": "Google Gemini", "keys": ["GEMINI_API_KEY", "GOOGLE_API_KEY"], "model_secret": "GEMINI_MODEL",
               "model": "gemini-2.5-flash"},
    "anthropic": {"label": "Anthropic Claude", "keys": ["ANTHROPIC_API_KEY"], "model_secret": "ANTHROPIC_MODEL",
                  "model": "claude-haiku-5-5"},
}

DEFAULT_SYSTEM = (
    "You are an experienced English teacher for Vietnamese learners. Reply in Vietnamese unless asked otherwise, "
    "keep English examples in English. Be accurate, concise and well structured. "
    "Never invent errors that are not in the learner's text."
)


def get_secret(name):
    v = st.session_state.get(f"key_{name}")
    if v and str(v).strip():
        return str(v).strip()
    try:
        v = st.secrets.get(name, "")
        if v:
            return str(v)
    except Exception:
        pass
    return os.getenv(name, "")


def provider_key(p):
    for name in PROVIDERS[p]["keys"]:
        k = get_secret(name)
        if k:
            return k
    return ""


def get_model(p):
    m = st.session_state.get(f"model_{p}")
    if m and m.strip():
        return m.strip()
    return get_secret(PROVIDERS[p]["model_secret"]) or PROVIDERS[p]["model"]


def available_providers():
    return [p for p in PROVIDERS if provider_key(p)]


def active_provider():
    sel = st.session_state.get("ai_provider_sel", "auto")
    avail = available_providers()
    if sel == "auto":
        return avail[0] if avail else None
    return sel if sel in avail else None


def ai_ready():
    return active_provider() is not None


def ask_ai(prompt=None, system=DEFAULT_SYSTEM, messages=None, provider=None, max_tokens=2500):
    """Gọi AI. Trả về (văn bản, lỗi). Chỉ dùng thư viện requests."""
    p = provider or active_provider()
    if not p:
        return None, "Chưa có API key. Hãy nhập key trong thanh bên → 'Cài đặt AI' hoặc trong secrets.toml."
    msgs = messages or [{"role": "user", "content": prompt}]
    key, model, label = provider_key(p), get_model(p), PROVIDERS[p]["label"]
    try:
        if p == "openai":
            r = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "system", "content": system}] + msgs,
                      "max_completion_tokens": max_tokens},
                timeout=90)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"], None
        if p == "gemini":
            contents = [{"role": "model" if m["role"] == "assistant" else "user",
                         "parts": [{"text": m["content"]}]} for m in msgs]
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json={"contents": contents, "systemInstruction": {"parts": [{"text": system}]}},
                timeout=90)
            r.raise_for_status()
            data = r.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(x.get("text", "") for x in parts), None
        if p == "anthropic":
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": model, "max_tokens": max_tokens, "system": system, "messages": msgs},
                timeout=90)
            r.raise_for_status()
            blocks = r.json().get("content", [])
            return "".join(b.get("text", "") for b in blocks if b.get("type") == "text"), None
    except requests.HTTPError as e:
        body = e.response.text[:300] if e.response is not None else ""
        return None, f"{label} trả về lỗi HTTP {getattr(e.response, 'status_code', '?')}: {body}"
    except Exception as e:
        return None, f"Không thể kết nối {label}: {e}"
    return None, "Nhà cung cấp AI không hợp lệ."


def ai_show(prompt, system=DEFAULT_SYSTEM, title="🤖 Phân tích từ AI"):
    with st.spinner("AI đang phân tích..."):
        text, err = ask_ai(prompt, system)
    if err:
        st.error(err)
        return None
    st.markdown(f"### {title}")
    p = active_provider()
    if p:
        st.caption(f"Nguồn: {PROVIDERS[p]['label']} · model {get_model(p)}")
    st.markdown(text)
    return text


def extract_json(text):
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text).strip()
    cands = []
    for o, c in (("[", "]"), ("{", "}")):
        i, j = t.find(o), t.rfind(c)
        if i != -1 and j > i:
            cands.append((i, t[i:j + 1]))
    for _, chunk in sorted(cands):
        try:
            return json.loads(chunk)
        except Exception:
            continue
    return None


def normalize_ai_questions(data, topic="ai"):
    items = data.get("questions", data) if isinstance(data, dict) else data
    out = []
    for i, it in enumerate(items if isinstance(items, list) else []):
        try:
            opts = [str(o).strip() for o in it["options"]]
            idx = int(it.get("answer_index", it.get("answer", 0)))
            if len(opts) < 3 or not (0 <= idx < len(opts)) or len(set(opts)) != len(opts):
                continue
            out.append({
                "id": "ai-" + hashlib.md5((str(it["question"]) + str(i)).encode()).hexdigest()[:8],
                "q": str(it["question"]), "options": opts, "answer": opts[idx],
                "exp": str(it.get("explanation_vi", it.get("explanation", ""))), "topic": topic,
            })
        except Exception:
            continue
    return out


def ai_make_questions(instruction, n=5):
    system = "You are an English exam writer. Return ONLY valid JSON, with no markdown and no extra text."
    prompt = (f"{instruction}\n\nCreate exactly {n} multiple-choice questions. Return a JSON array. Each item must be: "
              '{"question": "...", "options": ["...", "...", "...", "..."], "answer_index": 0, '
              '"explanation_vi": "short explanation in Vietnamese"}. '
              "Exactly 4 distinct options and exactly one correct answer; vary the position of the correct answer.")
    text, err = ask_ai(prompt, system, max_tokens=3500)
    if err:
        return [], err
    qs = normalize_ai_questions(extract_json(text))
    if not qs:
        return [], "AI trả về dữ liệu không đúng định dạng. Hãy thử lại."
    return qs, None


# ---------- Nhận dạng giọng nói (Whisper / Gemini) ----------

def transcribe_audio(data, filename="audio.wav", mime="audio/wav"):
    err = None
    k = get_secret("OPENAI_API_KEY")
    if k:
        try:
            r = requests.post("https://api.openai.com/v1/audio/transcriptions",
                              headers={"Authorization": f"Bearer {k}"},
                              data={"model": "whisper-1", "language": "en"},
                              files={"file": (filename, data, mime)}, timeout=120)
            r.raise_for_status()
            return r.json().get("text", ""), None
        except Exception as e:
            err = f"Whisper: {e}"
    gk = provider_key("gemini")
    if gk:
        try:
            body = {"contents": [{"parts": [
                {"text": "Transcribe this English audio exactly as spoken. Return only the transcript."},
                {"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode()}}]}]}
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{get_model('gemini')}:generateContent",
                headers={"x-goog-api-key": gk, "Content-Type": "application/json"}, json=body, timeout=120)
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            return "".join(x.get("text", "") for x in parts).strip(), None
        except Exception as e:
            err = f"Gemini: {e}"
    return None, err or "Cần OPENAI_API_KEY (Whisper) hoặc GEMINI_API_KEY để tự động nhận dạng giọng nói."


# =========================================================
# 10. NGUỒN NGOÀI: TTS · TỪ ĐIỂN · WIKIPEDIA · YOUTUBE · GOOGLE
# =========================================================

ACCENTS = {"Anh - Mỹ": "com", "Anh - Anh": "co.uk", "Anh - Úc": "com.au", "Anh - Ấn Độ": "co.in"}


@st.cache_data(show_spinner=False, max_entries=300)
def tts_bytes(text, slow=False, tld="com"):
    try:
        buf = io.BytesIO()
        gTTS(text=text, lang="en", slow=slow, tld=tld).write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None


def play_text(text, slow=False, tld="com"):
    data = tts_bytes(text, slow, tld)
    if data:
        st.audio(data, format="audio/mp3")
    else:
        st.warning("Không tạo được âm thanh (cần kết nối Internet cho gTTS).")


@st.cache_data(ttl=86400, show_spinner=False)
def lookup_word(word):
    try:
        r = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{quote_plus(word)}", timeout=12)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def dictionary_widget(key):
    w = st.text_input("Nhập từ tiếng Anh cần tra (Enter để tra)", key=f"dict_{key}")
    w = w.strip()
    if not w:
        return
    first = w.split()[0]
    data = lookup_word(first)
    if not data or not isinstance(data, list):
        st.warning("Không tìm thấy trong từ điển trực tuyến. Hãy thử các liên kết bên dưới.")
    else:
        entry = data[0]
        st.markdown(f"### {entry.get('word', first)}  `{entry.get('phonetic', '')}`")
        audio_url = next((p["audio"] for p in entry.get("phonetics", []) if p.get("audio")), None)
        if audio_url:
            st.audio(audio_url)
        for m in entry.get("meanings", [])[:4]:
            st.markdown(f"**{m.get('partOfSpeech', '')}**")
            for d in m.get("definitions", [])[:3]:
                st.write("• " + d.get("definition", ""))
                if d.get("example"):
                    st.caption("Ví dụ: " + d["example"])
        st.caption("Nguồn: dictionaryapi.dev")
    q = quote_plus(first)
    st.markdown(
        f"[Cambridge](https://dictionary.cambridge.org/dictionary/english/{q}) · "
        f"[Google Dịch](https://translate.google.com/?sl=en&tl=vi&text={q}&op=translate) · "
        f"[Google](https://www.google.com/search?q=define+{q}) · "
        f"[YouTube: cách phát âm](https://www.youtube.com/results?search_query=how+to+pronounce+{q})")


@st.cache_data(ttl=3600, show_spinner=False)
def wiki_search(query):
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=15,
                         params={"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": 6})
        return [x["title"] for x in r.json()["query"]["search"]]
    except Exception:
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def wiki_extract(title):
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=15,
                         params={"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                 "redirects": 1, "titles": title, "format": "json"})
        pages = r.json()["query"]["pages"]
        return next(iter(pages.values())).get("extract", "")
    except Exception:
        return ""


def youtube_id(url):
    m = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


def get_youtube_transcript(video_id):
    if YouTubeTranscriptApi is None:
        return None, "Chưa cài thư viện youtube-transcript-api (xem requirements.txt)."
    langs = ["en", "en-US", "en-GB"]
    try:
        try:
            fetched = YouTubeTranscriptApi().fetch(video_id, languages=langs)
            text = " ".join(s.text if hasattr(s, "text") else s["text"] for s in fetched)
        except Exception:
            data = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
            text = " ".join(d["text"] for d in data)
        return re.sub(r"\s+", " ", text).strip(), None
    except Exception as e:
        return None, f"Không lấy được phụ đề tiếng Anh của video này: {e}"


def yt_search_url(q):
    return f"https://www.youtube.com/results?search_query={quote_plus(q)}"


def google_search_url(q):
    return f"https://www.google.com/search?q={quote_plus(q)}"


# =========================================================
# 11. THÀNH PHẦN DÙNG CHUNG: BÀI TRẮC NGHIỆM, ĐIỀN KHUYẾT, GHI ÂM
# =========================================================

def get_nonce(key):
    return st.session_state.setdefault("_nonce", {}).get(key, 0)


def bump_nonce(key):
    n = st.session_state.setdefault("_nonce", {})
    n[key] = n.get(key, 0) + 1


def render_quiz(qkey, questions, skill, activity, item_id=None, pass_pct=70, shuffle=True):
    """Bài trắc nghiệm dùng chung. Mỗi câu: {id,q,options,answer,exp,topic}."""
    if not questions:
        st.info("Chưa có câu hỏi.")
        return
    fkey = f"{qkey}#{get_nonce(qkey)}"
    rng = random.Random(fkey)
    prepared = []
    for q in questions:
        opts = list(q["options"])
        if shuffle:
            rng.shuffle(opts)
        prepared.append({**q, "options": opts})
    with st.form(f"form_{fkey}"):
        picks = []
        for i, q in enumerate(prepared):
            st.markdown(f"**Câu {i + 1}.** {q['q']}")
            picks.append(st.radio(f"Câu {i + 1}", q["options"], index=None, key=f"r_{fkey}_{i}",
                                  label_visibility="collapsed"))
        submitted = st.form_submit_button("✅ Nộp bài")
    if not submitted:
        return
    if any(p is None for p in picks):
        st.warning("Một số câu chưa được chọn — các câu bỏ trống tính là sai.")
    score, wrong, right_ids, topic_res = 0, [], [], {}
    for i, q in enumerate(prepared):
        ok = picks[i] == q["answer"]
        t = q.get("topic")
        if t:
            tr = topic_res.setdefault(t, [0, 0])
            tr[1] += 1
            tr[0] += 1 if ok else 0
        if ok:
            score += 1
            right_ids.append(q.get("id"))
            st.success(f"Câu {i + 1}: Chính xác — {q['answer']}")
        else:
            chosen = f"bạn chọn: {picks[i]}" if picks[i] else "bạn chưa chọn"
            st.error(f"Câu {i + 1}: Sai ({chosen}). Đáp án đúng: **{q['answer']}**")
            wrong.append(q)
        if q.get("exp"):
            st.caption("💡 " + q["exp"])
    pct = show_result(score, len(prepared))
    if len(topic_res) > 1:
        rows = [{"Chủ đề": GRAMMAR.get(k, {}).get("title", k), "Đúng": v[0], "Tổng": v[1],
                 "Tỷ lệ": f"{v[0] / v[1] * 100:.0f}%"} for k, v in topic_res.items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    topic_stats = {k: tuple(v) for k, v in topic_res.items() if k in GRAMMAR}
    record_result(skill, activity, score, len(prepared), item_id=item_id, pass_pct=pass_pct,
                  topic_results=topic_stats, wrong=wrong if skill == "grammar" else None,
                  right_ids=right_ids if skill == "grammar" else None)
    if item_id and pct >= pass_pct:
        st.balloons()
    st.button("🔄 Làm lại bài này", key=f"redo_{fkey}", on_click=bump_nonce, args=(qkey,))


def norm_answer(s):
    return re.sub(r"[^a-z0-9\s']", "", expand_contractions(str(s).lower())).strip()


def render_gap_form(qkey, labels, answers, skill, activity, item_id=None, pass_pct=70):
    """Điền khuyết: labels là danh sách nhãn, answers là danh sách các đáp án chấp nhận."""
    fkey = f"{qkey}#{get_nonce(qkey)}"
    with st.form(f"form_{fkey}"):
        vals = []
        for i, lab in enumerate(labels):
            st.markdown(lab)
            vals.append(st.text_input(f"Đáp án {i + 1}", key=f"g_{fkey}_{i}"))
        submitted = st.form_submit_button("✅ Kiểm tra")
    if not submitted:
        return
    score = 0
    for i, accepted in enumerate(answers):
        ok = norm_answer(vals[i]) in [norm_answer(a) for a in accepted]
        if ok:
            score += 1
            st.success(f"Câu {i + 1}: Chính xác — {accepted[0]}")
        else:
            st.error(f"Câu {i + 1}: Đáp án đúng: **{accepted[0]}**")
    pct = show_result(score, len(answers))
    record_result(skill, activity, score, len(answers), item_id=item_id, pass_pct=pass_pct)
    if item_id and pct >= pass_pct:
        st.balloons()
    st.button("🔄 Làm lại", key=f"redo_{fkey}", on_click=bump_nonce, args=(qkey,))


def record_widget(key):
    if hasattr(st, "audio_input"):
        return st.audio_input("🎙️ Nhấn để ghi âm, nhấn lại để dừng", key=key)
    st.info("Phiên bản Streamlit hiện tại chưa có ghi âm trực tiếp. Hãy tải lên một tệp âm thanh.")
    return st.file_uploader("Tải tệp ghi âm (wav/mp3/m4a)", type=["wav", "mp3", "m4a", "ogg", "webm"], key=key + "_up")


def audio_mime(f):
    return getattr(f, "type", None) or "audio/wav"


def source_links_row(topic):
    """Hàng liên kết nhanh đến YouTube / Google cho một chủ đề."""
    st.markdown(
        f"🔎 Tìm thêm: [YouTube]({yt_search_url(topic)}) · [Google]({google_search_url(topic)}) · "
        f"[Google Dịch](https://translate.google.com/?sl=en&tl=vi&op=translate)")


def transcript_quiz_workflow(prefix, text, skill, level, kind):
    """Từ một văn bản/transcript bất kỳ: hiển thị, nhờ AI tạo câu hỏi và tóm tắt/từ vựng."""
    h = hashlib.md5(text.encode("utf-8")).hexdigest()[:10]
    with st.expander("📄 Xem nội dung / transcript", expanded=(skill == "reading")):
        st.write(text)
    n = st.slider("Số câu hỏi AI tạo", 3, 8, 5, key=f"{prefix}_n")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🤖 Tạo câu hỏi bằng AI", key=f"{prefix}_gen", disabled=not ai_ready()):
            with st.spinner("AI đang soạn câu hỏi..."):
                qs, err = ai_make_questions(
                    f"Based ONLY on the text below, write {kind} questions for CEFR level {level}.\n\nTEXT:\n{text[:4000]}", n)
            if err:
                st.error(err)
            else:
                st.session_state[f"{prefix}_qs"] = {"hash": h, "qs": qs}
                bump_nonce(f"{prefix}_quiz")
    with c2:
        if st.button("🇻🇳 Tóm tắt + từ vựng quan trọng (AI)", key=f"{prefix}_sum", disabled=not ai_ready()):
            ai_show(f"Summarize this text in Vietnamese (3-4 sentences), then list 8 important English words/phrases "
                    f"with IPA, Vietnamese meaning and one example each.\n\nTEXT:\n{text[:4000]}", title="📝 Tóm tắt & từ vựng")
    if not ai_ready():
        st.info("Nhập API key (thanh bên → Cài đặt AI) để AI tạo câu hỏi.")
    pack = st.session_state.get(f"{prefix}_qs")
    if pack and pack["hash"] == h:
        st.markdown("#### ❓ Câu hỏi do AI tạo")
        render_quiz(f"{prefix}_quiz", pack["qs"], skill, f"AI {skill} (nguồn ngoài)", pass_pct=70, shuffle=False)


# =========================================================
# 12. MÀN HÌNH MỞ ĐẦU & THANH BÊN
# =========================================================

def restore_user(d):
    d = normalize_user(d)
    st.session_state["user"] = d
    st.session_state["menu"] = d["last_menu"] if d.get("last_menu") in MENUS else MENU_HOME
    st.session_state["welcome_msg"] = f"Đã khôi phục hồ sơ của {d['name']}."
    save_user()


def page_welcome():
    st.markdown('<div class="main-title">ENGLISH LEARNING ACADEMY</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Ngữ pháp · Writing · Listening · Reading · Speaking · Tiến độ</div>',
                unsafe_allow_html=True)
    st.divider()
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("👋 Bắt đầu học")
        with st.form("login_form"):
            name = st.text_input("Tên của bạn", placeholder="Ví dụ: Nguyễn Văn An")
            level = st.selectbox("Trình độ mục tiêu", LEVELS, index=1)
            go = st.form_submit_button("🚀 Bắt đầu / Tiếp tục học")
        if go:
            if not name.strip():
                st.warning("Vui lòng nhập tên của bạn.")
            else:
                login(name.strip(), level)
                st.rerun()
        st.caption("Nhập lại đúng tên đã dùng trước đây để tiếp tục tiến độ đang học. "
                   "Tiến độ được lưu tự động sau mỗi bài tập.")
    with c2:
        st.subheader("📂 Hồ sơ đã lưu")
        users = list_users()
        if users:
            names = [x[0] for x in users]
            pick = st.selectbox("Chọn hồ sơ để tiếp tục", names)
            if st.button("▶️ Tiếp tục với hồ sơ này"):
                login(pick, "B1")
                st.rerun()
        else:
            st.info("Chưa có hồ sơ nào trên máy chủ này.")
        up = st.file_uploader("Hoặc khôi phục từ tệp tiến độ (.json)", type=["json"])
        if up is not None and st.button("♻️ Khôi phục từ tệp"):
            try:
                restore_user(json.load(up))
                st.rerun()
            except Exception as e:
                st.error(f"Tệp không hợp lệ: {e}")
    st.info("💡 Nếu chạy trên Streamlit Cloud, dữ liệu trên máy chủ có thể bị xoá khi ứng dụng khởi động lại. "
            "Hãy tải tệp tiến độ (.json) ở mục 📊 Tiến độ để sao lưu.")


def go_to(menu):
    st.session_state["menu"] = menu


def sidebar():
    u = st.session_state["user"]
    sb = st.sidebar
    sb.title("📚 English Academy")
    sb.markdown(f"👤 **{u['name']}**")
    lv = sb.selectbox("Trình độ", LEVELS, index=LEVELS.index(u["level"]))
    if lv != u["level"]:
        u["level"] = lv
        save_user()
    done, total, frac = overall_completion()
    sb.progress(min(frac, 1.0), text=f"Đã hoàn thành {done}/{total} bài ({frac * 100:.0f}%)")
    if st.session_state.get("menu") not in MENUS:
        st.session_state["menu"] = MENU_HOME
    menu = sb.radio("Chọn chức năng", MENUS, key="menu")

    with st.sidebar.expander("⚙️ Cài đặt AI (ChatGPT · Gemini · Claude)"):
        st.selectbox("Nhà cung cấp", ["auto"] + list(PROVIDERS), key="ai_provider_sel",
                     format_func=lambda x: "Tự động (key đầu tiên có sẵn)" if x == "auto" else PROVIDERS[x]["label"])
        for p, info in PROVIDERS.items():
            st.text_input(f"{info['label']} - API key", type="password", key=f"key_{info['keys'][0]}")
            st.text_input("Model", value=get_secret(info["model_secret"]) or info["model"], key=f"model_{p}")
        ap = active_provider()
        if ap:
            st.success(f"Đang dùng: {PROVIDERS[ap]['label']}")
        else:
            st.warning("Chưa có API key. Các bài vẫn dùng được, chỉ thiếu phần AI.")
        st.caption("Key chỉ giữ trong phiên làm việc. Có thể đặt cố định trong .streamlit/secrets.toml.")
    if st.session_state.get("save_error"):
        sb.warning("Không ghi được tệp tiến độ trên máy chủ. Hãy tải bản sao lưu ở mục Tiến độ.")
    if sb.button("🚪 Đổi người học / Thoát"):
        logout()
        st.rerun()
    sb.caption("Learn · Practice · Improve")
    return menu


# =========================================================
# 13. TRANG CHỦ
# =========================================================

def page_home():
    u = st.session_state["user"]
    msg = st.session_state.pop("welcome_msg", None)
    if msg:
        st.success(msg)
    st.markdown('<div class="main-title">ENGLISH LEARNING ACADEMY</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub-title">Xin chào {u["name"]} · Trình độ {u["level"]}</div>', unsafe_allow_html=True)
    hist = u["history"]
    avg = sum(h["pct"] for h in hist) / len(hist) if hist else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Trình độ hiện tại", u["level"])
    c2.metric("Lượt luyện tập", len(hist))
    c3.metric("Điểm trung bình", f"{avg:.1f}%")
    c4.metric("Chuỗi ngày học", f"{compute_streak(hist)} ngày")

    done, total, frac = overall_completion()
    st.progress(min(frac, 1.0), text=f"Tiến độ tổng: {done}/{total} bài ({frac * 100:.0f}%)")

    st.subheader("📈 Tiến độ đang hoàn thành")
    for s in SKILLS:
        d, t = completion(s)
        a, b, c = st.columns([2, 5, 2])
        a.markdown(f"**{SKILL_LABEL[s]}**")
        b.progress(min(d / t, 1.0) if t else 0.0, text=f"{d}/{t}")
        c.button("Học tiếp ▶", key=f"home_go_{s}", on_click=go_to, args=(SKILL_MENU[s],))

    fracs = {s: completion(s)[0] / completion(s)[1] for s in SKILLS}
    nxt = min(fracs, key=fracs.get)
    st.info(f"🎯 Gợi ý hôm nay: luyện **{SKILL_LABEL[nxt]}** (mới hoàn thành {fracs[nxt] * 100:.0f}%).")

    weak = [(k, v[0] / v[1]) for k, v in u["topic_stats"].items() if v[1] >= 3 and k in GRAMMAR]
    if weak:
        weak.sort(key=lambda x: x[1])
        st.warning("📌 Chủ đề ngữ pháp cần ôn: " + "; ".join(
            f"{GRAMMAR[k]['title']} ({p * 100:.0f}%)" for k, p in weak[:3]))

    st.subheader("🧭 Lộ trình")
    st.dataframe(pd.DataFrame({
        "Trình độ": LEVELS,
        "Mục tiêu": ["Giao tiếp trong tình huống quen thuộc", "Diễn đạt ý kiến, xử lý tình huống thông thường",
                     "Dùng tiếng Anh độc lập trong học tập và công việc", "Dùng ngôn ngữ linh hoạt, học thuật, chuyên sâu"],
        "Gợi ý": ["Thì cơ bản, từ vựng đời sống, nghe câu ngắn", "Hoàn thành/quá khứ hoàn thành, điều kiện, viết email",
                  "Bị động, mệnh đề quan hệ rút gọn, essay, TOEIC", "Đảo ngữ, học thuật, nghe bài giảng, tranh luận"],
    }), hide_index=True)
    st.caption("Thứ tự gợi ý: ngữ pháp → đọc → nghe → viết → nói; dùng AI/YouTube để mở rộng nguồn học.")


# =========================================================
# 14. KIỂM TRA NGỮ PHÁP
# =========================================================

def page_grammar():
    u = st.session_state["user"]
    st.title("📝 Kiểm tra ngữ pháp")
    st.caption("Nội dung theo tài liệu tổng hợp ngữ pháp cơ bản (11 chủ đề). Đạt ≥ 70% để hoàn thành một chủ đề.")
    mode = st.radio("Chế độ", ["📘 Luyện theo chủ đề", "📝 Kiểm tra tổng hợp", "🤖 Câu hỏi do AI tạo", "📕 Sổ lỗi sai"],
                    horizontal=True)

    if mode.startswith("📘"):
        done = set(u["completed"]["grammar"])
        key = st.selectbox("Chọn chủ đề", list(GRAMMAR),
                           format_func=lambda k: ("✅ " if k in done else "⬜ ") + GRAMMAR[k]["title"])
        title = GRAMMAR[key]["title"]
        with st.expander("📖 Lý thuyết tóm tắt", expanded=False):
            st.markdown(GRAMMAR[key]["theory"])
        source_links_row("English grammar " + title.split(". ", 1)[-1])
        if st.button("🤖 Nhờ AI giải thích sâu chủ đề này", disabled=not ai_ready(), key=f"gx_{key}"):
            ai_show(f"Explain this English grammar topic for a Vietnamese learner at level {u['level']}: {title}. "
                    "Give clear rules, common mistakes, 5 examples with Vietnamese translation, and 3 short practice questions "
                    "with answers.", title=f"🤖 {title}")
        render_quiz(f"gram_{key}", GRAMMAR_BANK[key], "grammar", f"Chủ đề: {title}", item_id=key, pass_pct=70)

    elif mode.startswith("📝"):
        sel = st.multiselect("Chủ đề cần kiểm tra", list(GRAMMAR), default=list(GRAMMAR),
                             format_func=lambda k: GRAMMAR[k]["title"])
        n = st.slider("Số câu", 5, 40, 15)
        if st.button("🎲 Tạo bài kiểm tra mới"):
            pool = [q for t in sel for q in GRAMMAR_BANK[t]]
            if not pool:
                st.warning("Hãy chọn ít nhất một chủ đề.")
            else:
                st.session_state["gram_mixed"] = random.sample(pool, min(n, len(pool)))
                bump_nonce("gram_mixed")
        if st.session_state.get("gram_mixed"):
            render_quiz("gram_mixed", st.session_state["gram_mixed"], "grammar", "Kiểm tra tổng hợp", pass_pct=70)
        else:
            st.info("Chọn chủ đề, số câu rồi bấm 'Tạo bài kiểm tra mới'.")

    elif mode.startswith("🤖"):
        st.write("AI (ChatGPT / Gemini / Claude) tạo thêm câu hỏi theo chủ đề bạn chọn.")
        topic = st.text_input("Chủ đề ngữ pháp", value="Present Perfect vs Past Simple")
        n = st.slider("Số câu", 3, 10, 5)
        if st.button("✨ Tạo câu hỏi bằng AI", disabled=not ai_ready()):
            with st.spinner("AI đang soạn câu hỏi..."):
                qs, err = ai_make_questions(
                    f"Write English grammar multiple-choice questions for CEFR level {u['level']} about: {topic}. "
                    "Each question must be a sentence with a blank or a short question.", n)
            if err:
                st.error(err)
            else:
                st.session_state["gram_ai"] = qs
                bump_nonce("gram_ai")
        if not ai_ready():
            st.warning("Cần nhập API key trong thanh bên để dùng tính năng này.")
        if st.session_state.get("gram_ai"):
            render_quiz("gram_ai", st.session_state["gram_ai"], "grammar", "Ngữ pháp - câu hỏi AI", pass_pct=70, shuffle=False)

    else:
        nb = u["notebook"]
        if not nb:
            st.success("Sổ lỗi sai đang trống. Các câu sai sẽ tự động được lưu ở đây để ôn lại.")
            return
        st.write(f"Bạn có **{len(nb)}** câu cần ôn lại.")
        st.dataframe(pd.DataFrame([{"Chủ đề": GRAMMAR.get(x["topic"], {}).get("title", x["topic"]), "Câu hỏi": x["q"],
                                    "Đáp án đúng": x["answer"], "Giải thích": x["exp"]} for x in nb]), hide_index=True)
        if st.button("🔁 Luyện lại các câu đã sai"):
            st.session_state["gram_review"] = [dict(x) for x in nb[-20:]]
            bump_nonce("gram_review")
        if st.session_state.get("gram_review"):
            render_quiz("gram_review", st.session_state["gram_review"], "grammar", "Ôn câu sai", pass_pct=70)


# =========================================================
# 15. WRITING
# =========================================================

def sentence_exercise(item, header_md, activity, ai_task):
    key = f"w_{item['id']}"
    fkey = f"{key}#{get_nonce(key)}"
    st.markdown(header_md)
    with st.form(f"form_{fkey}"):
        ans = st.text_input("Câu trả lời tiếng Anh của bạn", key=f"in_{fkey}")
        use_ai = st.checkbox("Nhờ AI phân tích chi tiết (nếu có API key)", disabled=not ai_ready(), key=f"ai_{fkey}")
        sub = st.form_submit_button("✅ Kiểm tra")
    if not sub:
        return
    if not ans.strip():
        st.warning("Vui lòng nhập câu trả lời.")
        return
    norm_refs = [norm_sentence(a) for a in item["answers"]]
    ok = norm_sentence(ans) in norm_refs
    best = max(item["answers"], key=lambda a: difflib.SequenceMatcher(None, tokenize(a), tokenize(ans)).ratio())
    acc, html = diff_html(best, ans)
    if ok:
        st.success("Chính xác! ✔")
    elif acc >= 75:
        st.warning("Gần đúng — còn khác đáp án mẫu. Có thể bạn viết đúng theo cách khác: hãy bật AI để kiểm tra.")
    else:
        st.error("Chưa đúng. Hãy xem đáp án và giải thích bên dưới.")
    show_diff(acc, html)
    st.markdown("**Đáp án tham khảo:**")
    for a in item["answers"][:3]:
        st.code(a, language=None)
    st.info("💡 " + item["exp"])
    if use_ai:
        ai_show(f"{ai_task}\nĐề bài: {header_md}\nĐáp án mẫu: {item['answers'][0]}\nBài làm của học viên: {ans}\n\n"
                "Hãy: 1) đánh giá mức độ chính xác (nếu câu của học viên cũng đúng ngữ pháp và đúng nghĩa thì nói rõ); "
                "2) chỉ ra lỗi thật sự (nếu có); 3) giải thích thì/cấu trúc đã dùng; 4) đưa câu sửa và 2 ví dụ tương tự.")
    record_result("writing", activity, 1 if ok else 0, 1, item_id=item["id"], pass_pct=100)
    st.button("🔄 Làm lại câu này", key=f"redo_{fkey}", on_click=bump_nonce, args=(key,))


def page_writing():
    u = st.session_state["user"]
    st.title("✍️ Writing")
    mode = st.radio("Dạng bài", ["🔤 Dịch câu Việt → Anh", "🔁 Viết lại câu", "📝 Email / đoạn văn / bài luận",
                                 "🤖 Chấm bài viết bất kỳ (AI)"], horizontal=True)
    if mode.startswith("🔤"):
        lv = st.selectbox("Lọc trình độ", ["Tất cả"] + LEVELS)
        items = [x for x in WRITING_TRANSLATION if lv == "Tất cả" or x["level"] == lv]
        if not items:
            st.info("Không có câu ở trình độ này.")
            return
        item = st.selectbox("Chọn câu", items, format_func=lambda x: f"{'✅' if is_done('writing', x['id']) else '⬜'} "
                                                                     f"[{x['level']}] {x['topic']}: {x['vi']}")
        sentence_exercise(item, f"### {item['vi']}\n*Chủ điểm: {item['topic']} · Trình độ {item['level']}*",
                          f"Dịch câu ({item['topic']})", "Chấm bài dịch Việt → Anh.")
    elif mode.startswith("🔁"):
        items = WRITING_TRANSFORM
        item = st.selectbox("Chọn câu", items, format_func=lambda x: f"{'✅' if is_done('writing', x['id']) else '⬜'} "
                                                                     f"[{x['level']}] {x['original']}")
        sentence_exercise(item, f"### {item['original']}\n**{item['instruction']}**", "Viết lại câu",
                          "Chấm bài viết lại câu (sentence transformation).")
    elif mode.startswith("📝"):
        task = st.selectbox("Chọn đề bài", WRITING_FREE,
                            format_func=lambda x: f"{'✅' if is_done('writing', x['id']) else '⬜'} [{x['level']}] {x['title']}")
        st.markdown(f"**Đề bài:** {task['prompt']}")
        if task.get("source"):
            st.info(task["source"])
        if task.get("chart"):
            st.bar_chart(pd.DataFrame({"Year": [2022, 2023, 2024, 2025], "Students": [120, 160, 210, 280]}).set_index("Year"))
        source_links_row("English writing " + task["title"])
        text = st.text_area("Bài viết của bạn", height=260, key=f"free_{task['id']}")
        st.caption(f"Số từ: {word_count(text)} (yêu cầu {task['min']}-{task['max']})")
        if st.button("📊 Chấm bài", key=f"free_btn_{task['id']}"):
            if not text.strip():
                st.warning("Hãy viết bài trước khi chấm.")
                return
            pts, notes = basic_writing_check(text, task["min"], task["max"])
            st.markdown("### Đánh giá nhanh (không cần AI)")
            for n in notes:
                st.write(n)
            score10 = pts * 2.5
            if ai_ready():
                ai_text = ai_show(
                    f"Evaluate this learner's writing (level {u['level']}).\nTask: {task['prompt']}\n"
                    f"{'Source text: ' + task['source'] if task.get('source') else ''}\nWord limit: {task['min']}-{task['max']}.\n\n"
                    f"LEARNER TEXT:\n{text}\n\nTrả lời bằng tiếng Việt theo cấu trúc: 1) Dòng đầu tiên: 'Điểm: x/10'; "
                    "2) Hoàn thành yêu cầu đề bài; 3) Ngữ pháp (chỉ nêu lỗi có thật, trích câu và sửa); 4) Từ vựng; "
                    "5) Mạch lạc & từ nối; 6) Bản viết lại tốt hơn.")
                s = parse_score10(ai_text)
                if s is not None:
                    score10 = s
            ok_len = task["min"] <= word_count(text) <= int(task["max"] * 1.3)
            record_result("writing", f"Viết: {task['title']}", score10, 10,
                          item_id=task["id"] if ok_len else None, pass_pct=50)
            if not ok_len:
                st.warning("Chưa đạt yêu cầu số từ nên bài chưa được tính hoàn thành.")
    else:
        kind = st.selectbox("Loại bài", ["Email", "Đoạn văn", "Bài luận (essay)", "IELTS Task 1/2", "Khác"])
        topic = st.text_input("Đề bài (không bắt buộc)")
        text = st.text_area("Dán bài viết tiếng Anh của bạn", height=280, key="free_any")
        st.caption(f"Số từ: {word_count(text)}")
        if st.button("🤖 Nhờ AI chấm và sửa bài", disabled=not ai_ready()):
            if not text.strip():
                st.warning("Hãy dán bài viết.")
            else:
                t = ai_show(f"Evaluate this {kind} written by a Vietnamese learner (level {u['level']}). "
                            f"Task: {topic or 'not specified'}.\n\nTEXT:\n{text}\n\n"
                            "Trả lời bằng tiếng Việt: dòng đầu 'Điểm: x/10'; nhận xét bố cục, ngữ pháp (chỉ lỗi có thật), "
                            "từ vựng, từ nối; bảng sửa lỗi (câu gốc → câu sửa → lý do); bản viết lại hoàn chỉnh.")
                if t:
                    record_result("writing", f"Chấm bài tự do ({kind})", parse_score10(t) or 5, 10)
        if not ai_ready():
            st.warning("Cần API key (thanh bên → Cài đặt AI) để AI chấm bài.")
            if text.strip():
                for n in basic_writing_check(text, 30, 400)[1]:
                    st.write(n)


# =========================================================
# 16. LISTENING
# =========================================================

def page_listening():
    u = st.session_state["user"]
    st.title("🎧 Listening")
    c1, c2, c3 = st.columns([3, 2, 1])
    with c1:
        mode = st.radio("Nguồn bài nghe", ["🎯 Bài nghe có sẵn", "✨ AI tạo bài nghe", "▶️ YouTube", "📁 Tải tệp âm thanh"])
    tld = ACCENTS[c2.selectbox("Giọng đọc", list(ACCENTS))]
    slow = c3.checkbox("Đọc chậm")

    if mode.startswith("🎯"):
        def lesson_label(i):
            L = LISTENING[i]
            n = sum(is_done("listening", f"{L['id']}:{m}") for m in LISTENING_MODES)
            return f"{'✅' if n == len(LISTENING_MODES) else '⬜'} {L['title']} - {L['level']} ({n}/{len(LISTENING_MODES)})"
        idx = st.selectbox("Chọn bài nghe", range(len(LISTENING)), format_func=lesson_label)
        L = LISTENING[idx]
        st.markdown(f"### {L['title']}")
        play_text(L["script"], slow, tld)
        st.caption("Nghe nhiều lần trước khi trả lời. Transcript chỉ nên xem sau khi làm xong.")
        mcode = st.radio("Dạng bài", list(LISTENING_MODES), format_func=LISTENING_MODES.get, horizontal=True)
        item_id = f"{L['id']}:{mcode}"
        if mcode == "mcq":
            qs = [{"id": f"{L['id']}-m{i}", "q": q, "answer": c, "options": [c] + w, "exp": ""}
                  for i, (q, c, w) in enumerate(L["mcq"])]
            render_quiz(f"lis_{L['id']}_mcq", qs, "listening", f"Nghe: {L['title']} (trắc nghiệm)", item_id=item_id, pass_pct=60)
        elif mcode == "gap":
            render_gap_form(f"lis_{L['id']}_gap", [g[0] for g in L["gaps"]], [g[1] for g in L["gaps"]],
                            "listening", f"Nghe: {L['title']} (điền khuyết)", item_id=item_id, pass_pct=60)
        elif mcode == "tfn":
            qs = [{"id": f"{L['id']}-t{i}", "q": s, "answer": a, "options": ["True", "False", "Not Given"], "exp": ""}
                  for i, (s, a) in enumerate(L["tfn"])]
            render_quiz(f"lis_{L['id']}_tfn", qs, "listening", f"Nghe: {L['title']} (T/F/NG)", item_id=item_id,
                        pass_pct=60, shuffle=False)
        else:
            sub = st.radio("Phạm vi chép", ["Cả bài (tính hoàn thành khi ≥ 70%)", "Từng câu (luyện tập)"], horizontal=True)
            if sub.startswith("Cả"):
                fkey = f"dict_{L['id']}#{get_nonce('dict_' + L['id'])}"
                with st.form(f"form_{fkey}"):
                    txt = st.text_area("Nghe và chép lại nội dung", height=200)
                    ok = st.form_submit_button("✅ Kiểm tra chính tả")
                if ok:
                    acc, html = diff_html(L["script"], txt)
                    show_diff(acc, html)
                    st.metric("Độ chính xác theo từ", f"{acc:.1f}%")
                    st.info("Transcript chuẩn: " + L["script"])
                    record_result("listening", f"Nghe: {L['title']} (chính tả)", round(acc, 1), 100, item_id=item_id, pass_pct=70)
                    st.button("🔄 Làm lại", key=f"redo_{fkey}", on_click=bump_nonce, args=("dict_" + L["id"],))
            else:
                sents = split_sentences(L["script"])
                si = st.selectbox("Chọn câu", range(len(sents)), format_func=lambda i: f"Câu {i + 1}")
                play_text(sents[si], slow, tld)
                txt = st.text_input("Chép lại câu vừa nghe", key=f"sd_{L['id']}_{si}")
                if st.button("Kiểm tra câu", key=f"sdb_{L['id']}_{si}") and txt.strip():
                    acc, html = diff_html(sents[si], txt)
                    show_diff(acc, html)
                    st.metric("Độ chính xác", f"{acc:.0f}%")
                    record_result("listening", f"Chép câu {si + 1}: {L['title']}", round(acc, 1), 100)
        with st.expander("📜 Xem transcript"):
            st.write(L["script"])
        source_links_row(f"English listening practice {L['level']} {L['title']}")

    elif mode.startswith("✨"):
        topic = st.text_input("Chủ đề bài nghe", value="a conversation at a hotel reception")
        lv = st.selectbox("Trình độ", LEVELS, index=LEVELS.index(u["level"]))
        if st.button("✨ Tạo bài nghe mới", disabled=not ai_ready()):
            with st.spinner("AI đang soạn bài nghe..."):
                text, err = ask_ai(
                    f"Write an English listening script (about 110-140 words, CEFR {lv}) about: {topic}. "
                    'Return ONLY JSON: {"title": "...", "script": "...", "questions": [4 items each like '
                    '{"question": "...", "options": ["...","...","...","..."], "answer_index": 0, "explanation_vi": "..."}]}.',
                    system="You are an English listening test writer. Return only valid JSON.", max_tokens=3500)
            data = extract_json(text) if text else None
            if err or not isinstance(data, dict) or not data.get("script"):
                st.error(err or "AI trả về dữ liệu không đúng định dạng. Hãy thử lại.")
            else:
                st.session_state["ai_listen"] = {"title": data.get("title", "AI Listening"), "script": data["script"],
                                                 "qs": normalize_ai_questions(data, "ai")}
                bump_nonce("ai_listen")
        if not ai_ready():
            st.warning("Cần API key (thanh bên → Cài đặt AI).")
        pack = st.session_state.get("ai_listen")
        if pack:
            st.markdown(f"### {pack['title']}")
            play_text(pack["script"], slow, tld)
            render_quiz("ai_listen", pack["qs"], "listening", "AI listening", pass_pct=60, shuffle=False)
            with st.expander("📜 Xem transcript"):
                st.write(pack["script"])

    elif mode.startswith("▶️"):
        st.write("Dán liên kết YouTube (nên chọn video có phụ đề tiếng Anh). Ứng dụng sẽ lấy phụ đề để AI tạo câu hỏi.")
        q = st.text_input("Hoặc tìm video theo chủ đề", value=f"English listening practice {u['level']}")
        st.markdown(f"[🔎 Tìm trên YouTube]({yt_search_url(q)}) · [🔎 Tìm trên Google]({google_search_url(q + ' listening practice with transcript')})")
        url = st.text_input("Liên kết YouTube")
        vid = youtube_id(url)
        if url and not vid:
            st.error("Liên kết YouTube không hợp lệ.")
        if vid:
            st.video(url)
            if st.button("📥 Lấy phụ đề (transcript)"):
                with st.spinner("Đang lấy phụ đề..."):
                    t, err = get_youtube_transcript(vid)
                if err:
                    st.error(err)
                else:
                    st.session_state["yt_text"] = t
        manual = st.text_area("Hoặc dán transcript vào đây", height=120)
        text = manual.strip() or st.session_state.get("yt_text", "")
        if text:
            transcript_quiz_workflow("yt", text, "listening", u["level"], "listening comprehension")

    else:
        st.write("Tải tệp âm thanh tiếng Anh; ứng dụng nhận dạng giọng nói (Whisper/Gemini) rồi AI tạo câu hỏi.")
        up = st.file_uploader("Tệp MP3, WAV, M4A, MP4", type=["mp3", "wav", "m4a", "mp4", "ogg", "webm"])
        if up:
            st.audio(up)
            if st.button("📝 Nhận dạng giọng nói"):
                with st.spinner("Đang chuyển âm thanh thành văn bản..."):
                    t, err = transcribe_audio(up.getvalue(), up.name, up.type or "audio/mpeg")
                if err:
                    st.error(err)
                else:
                    st.session_state["up_text"] = t
        if st.session_state.get("up_text"):
            transcript_quiz_workflow("up", st.session_state["up_text"], "listening", u["level"], "listening comprehension")


# =========================================================
# 17. READING
# =========================================================

def build_cloze(text, n, seed):
    seen, uniq = set(), []
    for w in re.findall(r"[A-Za-z]{6,}", text):
        if w.lower() not in seen:
            seen.add(w.lower())
            uniq.append(w)
    rng = random.Random(seed)
    chosen = rng.sample(uniq, min(n, len(uniq)))
    chosen.sort(key=lambda w: text.lower().find(w.lower()))
    shown = text
    for i, w in enumerate(chosen, 1):
        shown = re.sub(rf"\b{re.escape(w)}\b", f"**( {i} ) ………**", shown, count=1, flags=re.I)
    return shown, chosen


def page_reading():
    u = st.session_state["user"]
    st.title("📚 Reading")
    mode = st.radio("Nguồn bài đọc", ["📖 Bài đọc có sẵn", "🌐 Wikipedia", "📋 Dán văn bản của bạn", "✨ AI tạo bài đọc"],
                    horizontal=True)
    with st.expander("🔤 Tra từ nhanh (từ điển trực tuyến)"):
        dictionary_widget("reading")

    if mode.startswith("📖"):
        def label(i):
            R = READING[i]
            n = sum(is_done("reading", f"{R['id']}:{m}") for m in READING_MODES)
            return f"{'✅' if n == len(READING_MODES) else '⬜'} {R['title']} - {R['level']} ({n}/{len(READING_MODES)})"
        idx = st.selectbox("Chọn bài đọc", range(len(READING)), format_func=label)
        R = READING[idx]
        st.markdown(f"### {R['title']}")
        st.markdown(R["text"].replace("\n", "  \n"))
        source_links_row("English reading practice " + R["title"])
        mcode = st.radio("Dạng bài", list(READING_MODES), format_func=READING_MODES.get, horizontal=True)
        item_id = f"{R['id']}:{mcode}"
        if mcode == "mcq":
            qs = [{"id": f"{R['id']}-m{i}", "q": q, "answer": c, "options": [c] + w, "exp": e}
                  for i, (q, c, w, e) in enumerate(R["mcq"])]
            render_quiz(f"read_{R['id']}_mcq", qs, "reading", f"Đọc: {R['title']} (trắc nghiệm)", item_id=item_id, pass_pct=60)
        elif mcode == "tfn":
            qs = [{"id": f"{R['id']}-t{i}", "q": s, "answer": a, "options": ["True", "False", "Not Given"], "exp": e}
                  for i, (s, a, e) in enumerate(R["tfn"])]
            render_quiz(f"read_{R['id']}_tfn", qs, "reading", f"Đọc: {R['title']} (T/F/NG)", item_id=item_id,
                        pass_pct=60, shuffle=False)
        elif mcode == "vocab":
            qs = [{"id": f"{R['id']}-v{i}", "q": f"Trong bài đọc, từ **'{w}'** có nghĩa là gì?", "answer": c,
                   "options": [c] + wr, "exp": e} for i, (w, c, wr, e) in enumerate(R["vocab"])]
            render_quiz(f"read_{R['id']}_vocab", qs, "reading", f"Đọc: {R['title']} (từ vựng)", item_id=item_id, pass_pct=60)
        else:
            n = st.slider("Số chỗ trống", 4, 10, 6, key=f"cz_n_{R['id']}")
            seed = f"{R['id']}-{get_nonce('cloze_' + R['id'])}-{n}"
            shown, words = build_cloze(R["text"], n, seed)
            st.markdown("**Điền từ còn thiếu (lấy từ chính bài đọc):**")
            st.markdown(shown.replace("\n", "  \n"))
            if st.checkbox("Gợi ý: hiện ngân hàng từ", key=f"cz_hint_{R['id']}"):
                bank = words[:]
                random.Random(seed).shuffle(bank)
                st.info(" · ".join(bank))
            render_gap_form(f"read_{R['id']}_cloze#{seed}", [f"Chỗ trống ( {i} )" for i in range(1, len(words) + 1)],
                            [[w] for w in words], "reading", f"Đọc: {R['title']} (cloze)", item_id=item_id, pass_pct=60)
            st.button("🎲 Đổi các chỗ trống", key=f"cz_new_{R['id']}", on_click=bump_nonce, args=("cloze_" + R["id"],))
        st.divider()
        st.subheader("✍️ Tóm tắt bài đọc")
        summ = st.text_area("Tóm tắt bằng lời của bạn (30-60 từ)", key=f"sum_{R['id']}")
        if st.button("Đánh giá tóm tắt", key=f"sumb_{R['id']}", disabled=not ai_ready()) and summ.strip():
            t = ai_show(f"Passage:\n{R['text']}\n\nLearner summary:\n{summ}\n\nĐánh giá bằng tiếng Việt: ý chính, diễn đạt lại "
                        "(paraphrase), ngữ pháp, từ vựng, độ dài. Dòng đầu: 'Điểm: x/10'. Đưa bản tóm tắt cải thiện.")
            if t:
                record_result("reading", f"Tóm tắt: {R['title']}", parse_score10(t) or 5, 10)

    elif mode.startswith("🌐"):
        st.write("Tìm một chủ đề trên Wikipedia tiếng Anh để đọc và luyện tập (nguồn: Wikipedia, giấy phép CC BY-SA).")
        q = st.text_input("Chủ đề cần đọc", value="Renewable energy")
        if st.button("🔎 Tìm bài"):
            st.session_state["wiki_titles"] = wiki_search(q)
        titles = st.session_state.get("wiki_titles", [])
        if titles:
            title = st.selectbox("Kết quả", titles)
            if st.button("📥 Tải nội dung"):
                txt = wiki_extract(title)
                if txt:
                    st.session_state["wiki_text"] = (title, txt[:2200].rsplit(".", 1)[0] + ".")
                else:
                    st.error("Không tải được nội dung.")
        if st.session_state.get("wiki_text"):
            title, txt = st.session_state["wiki_text"]
            st.markdown(f"### {title}")
            st.caption("Nguồn: Wikipedia (CC BY-SA)")
            transcript_quiz_workflow("wiki", txt, "reading", u["level"], "reading comprehension")

    elif mode.startswith("📋"):
        txt = st.text_area("Dán đoạn văn tiếng Anh (bài báo, email, tài liệu...) rồi để AI tạo câu hỏi", height=220)
        if txt.strip():
            transcript_quiz_workflow("paste", txt.strip(), "reading", u["level"], "reading comprehension")
        else:
            st.info("Hãy dán một đoạn văn tiếng Anh.")

    else:
        topic = st.text_input("Chủ đề", value="remote work and employee well-being")
        lv = st.selectbox("Trình độ", LEVELS, index=LEVELS.index(u["level"]))
        words = st.slider("Độ dài (từ)", 100, 300, 180, 20)
        if st.button("✨ Tạo bài đọc mới", disabled=not ai_ready()):
            with st.spinner("AI đang viết bài đọc..."):
                t, err = ask_ai(f"Write an original English reading passage (about {words} words, CEFR {lv}) about: {topic}. "
                                "Use 2-3 paragraphs. Return only the passage text, with no title and no commentary.")
            if err:
                st.error(err)
            else:
                st.session_state["ai_read"] = t.strip()
        if not ai_ready():
            st.warning("Cần API key (thanh bên → Cài đặt AI).")
        if st.session_state.get("ai_read"):
            transcript_quiz_workflow("airead", st.session_state["ai_read"], "reading", lv, "reading comprehension")


# =========================================================
# 18. SPEAKING
# =========================================================

def evaluate_speech_target(sel, spoken):
    acc, html = diff_html(sel["text"], spoken)
    st.metric("Độ khớp với câu mẫu", f"{acc:.0f}%")
    show_diff(acc, html)
    st.caption("Lưu ý: nhận dạng giọng nói tự sửa một phần lỗi phát âm, nên kết quả chỉ phản ánh mức độ rõ ràng, "
               "không thay thế giáo viên bản ngữ.")
    record_result("speaking", f"Nhại câu: {sel['text'][:40]}", round(acc, 1), 100, item_id=sel["id"], pass_pct=70)


def speaking_shadowing(tld, slow):
    lv = st.selectbox("Lọc trình độ", ["Tất cả"] + LEVELS, key="sp_lv")
    items = [s for s in SPEAK_SENTENCES if lv == "Tất cả" or s["level"] == lv]
    sel = st.selectbox("Chọn câu", items, format_func=lambda s: f"{'✅' if is_done('speaking', s['id']) else '⬜'} [{s['level']}] {s['text']}")
    st.markdown(f"### {sel['text']}")
    a, b = st.columns(2)
    with a:
        st.caption("Tốc độ thường")
        play_text(sel["text"], False, tld)
    with b:
        st.caption("Tốc độ chậm")
        play_text(sel["text"], True, tld)
    st.markdown(f"[🔎 Xem người bản ngữ đọc trên YouTube]({yt_search_url('pronounce ' + sel['text'])})")
    rec = record_widget(f"rec_{sel['id']}")
    if rec is not None and st.button("🎯 Chấm phát âm", key=f"grade_{sel['id']}"):
        with st.spinner("Đang nhận dạng giọng nói..."):
            text, err = transcribe_audio(rec.getvalue(), "speech.wav", audio_mime(rec))
        if err:
            st.error(err)
            st.info("Bạn có thể nhập thủ công hoặc tự đánh giá ở khung bên dưới.")
        else:
            st.write(f"**Máy nghe được:** {text}")
            evaluate_speech_target(sel, text)
    with st.expander("✍️ Không có API key? Nhập thủ công hoặc tự đánh giá"):
        manual = st.text_input("Gõ lại những gì bạn đã nói", key=f"man_{sel['id']}")
        if st.button("So sánh", key=f"cmp_{sel['id']}") and manual.strip():
            evaluate_speech_target(sel, manual)
        rate = st.slider("Tự đánh giá độ giống bản mẫu (1-5)", 1, 5, 3, key=f"self_{sel['id']}")
        if st.button("Lưu tự đánh giá", key=f"selfb_{sel['id']}"):
            record_result("speaking", f"Tự đánh giá: {sel['text'][:40]}", rate * 20, 100, item_id=sel["id"], pass_pct=80)
            st.success("Đã lưu.")


def speaking_prompts():
    u = st.session_state["user"]
    lv = st.selectbox("Lọc trình độ", ["Tất cả"] + LEVELS, key="sp2_lv")
    items = [p for p in SPEAK_PROMPTS if lv == "Tất cả" or p["level"] == lv]
    p = st.selectbox("Chọn câu hỏi", items, format_func=lambda x: f"{'✅' if is_done('speaking', x['id']) else '⬜'} [{x['level']}] {x['q']}")
    st.markdown(f"### {p['q']}")
    st.info("Gợi ý: " + p["hints"])
    st.caption("Hãy nói 45-90 giây. Chuẩn bị: mở bài → 2-3 ý chính có ví dụ → kết luận.")
    tkey = f"sp_text_{p['id']}"
    rec = record_widget(f"rec_{p['id']}")
    if rec is not None and st.button("📝 Chuyển giọng nói thành văn bản", key=f"tr_{p['id']}"):
        with st.spinner("Đang nhận dạng..."):
            text, err = transcribe_audio(rec.getvalue(), "speech.wav", audio_mime(rec))
        if err:
            st.error(err)
        else:
            st.session_state[tkey] = text
    transcript = st.text_area("Nội dung bài nói của bạn (tự động điền sau khi ghi âm, hoặc gõ thủ công)", key=tkey, height=160)
    wc = word_count(transcript)
    st.caption(f"Số từ: {wc}")
    if st.button("📊 Nhận xét bài nói", key=f"fb_{p['id']}") and transcript.strip():
        used = connectors_used(transcript)
        st.write("Từ nối đã dùng: " + (", ".join(used) if used else "chưa có — hãy thêm because, however, for example..."))
        score10 = min(wc / 60, 1) * 6 + min(len(used), 4)
        if ai_ready():
            t = ai_show(f"A Vietnamese learner (level {u['level']}) answered a speaking question.\nQuestion: {p['q']}\n"
                        f"Transcript of their answer:\n{transcript}\n\nĐánh giá bằng tiếng Việt: dòng đầu 'Điểm: x/10'; "
                        "độ trôi chảy & mạch lạc (qua transcript), ngữ pháp (chỉ lỗi thật, trích câu và sửa), từ vựng và gợi ý "
                        "từ/cụm nâng cấp, rồi đưa một bài nói mẫu khoảng 80 từ phù hợp trình độ.", title="🤖 Nhận xét bài nói")
            s = parse_score10(t)
            if s is not None:
                score10 = s
        else:
            st.info("Có API key, AI sẽ nhận xét chi tiết ngữ pháp và từ vựng.")
        record_result("speaking", f"Nói: {p['q'][:40]}", score10, 10, item_id=p["id"] if wc >= 25 else None, pass_pct=50)
        if wc < 25:
            st.warning("Bài nói còn ngắn (< 25 từ) nên chưa được tính hoàn thành.")
    if ai_ready() and st.button("💡 Xem bài nói mẫu (AI)", key=f"model_{p['id']}"):
        ai_show(f"Write a model spoken answer (about 80-100 words, CEFR {u['level']}, natural spoken style) to: {p['q']}. "
                "Then list 5 useful phrases from it with Vietnamese meanings.", title="💡 Bài nói mẫu")


def send_chat(text):
    sc = st.session_state["chat_scenario"]
    u = st.session_state["user"]
    system = (f"{SCENARIOS[sc]} The learner's level is {u['level']}. Stay in role and keep each reply to 1-3 short sentences, "
              "ending with a question to keep the conversation going. If the learner made a mistake, add a final line "
              "starting with '✏️ Sửa:' giving the corrected sentence and a brief explanation in Vietnamese. "
              "If there was no mistake, do not add that line.")
    msgs = st.session_state["chat_msgs"]
    msgs.append({"role": "user", "content": text})
    reply, err = ask_ai(messages=msgs, system=system, max_tokens=600)
    if err:
        msgs.pop()
        st.session_state["chat_error"] = err
    else:
        msgs.append({"role": "assistant", "content": reply})


def speaking_chat(tld):
    if not ai_ready():
        st.warning("Hội thoại với AI cần API key (thanh bên → Cài đặt AI).")
        return
    sc = st.selectbox("Tình huống", list(SCENARIOS))
    if st.session_state.get("chat_scenario") != sc:
        st.session_state["chat_scenario"] = sc
        st.session_state["chat_msgs"] = []
    msgs = st.session_state["chat_msgs"]
    if not msgs:
        if st.button("▶️ Bắt đầu hội thoại"):
            send_chat("Hello! Please start the conversation.")
            st.rerun()
        st.caption("AI đóng vai theo tình huống, trả lời ngắn và sửa lỗi của bạn bằng tiếng Việt.")
        return
    for i, m in enumerate(msgs):
        if i == 0:
            continue
        with st.chat_message(m["role"]):
            st.write(m["content"])
    if st.session_state.pop("chat_error", None):
        st.error("Không gọi được AI, hãy thử lại.")
    if msgs[-1]["role"] == "assistant":
        if st.checkbox("🔊 Đọc to câu trả lời của AI", key="chat_tts"):
            play_text(msgs[-1]["content"].split("✏️")[0], False, tld)
    with st.expander("🎙️ Nói thay vì gõ"):
        rec = record_widget("chat_rec")
        if rec is not None and st.button("Gửi bản ghi này", key="chat_send_rec"):
            text, err = transcribe_audio(rec.getvalue(), "speech.wav", audio_mime(rec))
            if err:
                st.error(err)
            else:
                send_chat(text)
                st.rerun()
    user_text = st.chat_input("Nhập câu trả lời bằng tiếng Anh...")
    if user_text:
        send_chat(user_text)
        st.rerun()
    turns = sum(1 for m in msgs if m["role"] == "user") - 1
    c1, c2 = st.columns(2)
    if c1.button("💾 Kết thúc & lưu kết quả"):
        record_result("speaking", f"Hội thoại AI: {sc}", min(max(turns, 0), 6), 6, item_id=None)
        st.success(f"Đã lưu {max(turns, 0)} lượt hội thoại.")
    if c2.button("🗑️ Làm mới hội thoại"):
        st.session_state["chat_msgs"] = []
        st.rerun()


def page_speaking():
    st.title("🎤 Speaking")
    c1, c2 = st.columns([4, 1])
    with c1:
        mode = st.radio("Dạng luyện nói", ["🔁 Nghe & nhại lại", "🗣️ Trả lời câu hỏi", "💬 Hội thoại với AI", "🔤 Phát âm từ vựng"],
                        horizontal=True)
    tld = ACCENTS[st.selectbox("Giọng mẫu", list(ACCENTS), key="sp_accent")]
    if mode.startswith("🔁"):
        speaking_shadowing(tld, False)
    elif mode.startswith("🗣️"):
        speaking_prompts()
    elif mode.startswith("💬"):
        speaking_chat(tld)
    else:
        st.write("Tra từ, nghe phát âm và luyện nói cụm từ của riêng bạn.")
        dictionary_widget("speaking")
        phrase = st.text_input("Nhập từ/cụm từ/câu để nghe mẫu", value="schedule")
        if phrase.strip():
            a, b = st.columns(2)
            with a:
                st.caption("Thường")
                play_text(phrase.strip(), False, tld)
            with b:
                st.caption("Chậm")
                play_text(phrase.strip(), True, tld)
        with st.expander("📘 Mẹo phát âm quan trọng"):
            st.markdown(
                "- **Đuôi -ed:** /ɪd/ sau âm /t/, /d/ (wanted); /t/ sau âm vô thanh (worked, stopped); /d/ sau các âm còn lại (played).\n"
                "- **Đuôi -s/-es:** /ɪz/ sau /s, z, ʃ, tʃ, dʒ/ (watches); /s/ sau âm vô thanh (books); /z/ sau các âm còn lại (days).\n"
                "- **Trọng âm:** danh từ/tính từ 2 âm tiết thường nhấn âm đầu (TAble); động từ thường nhấn âm sau (reLAX).\n"
                "- **Âm cuối:** đừng bỏ âm cuối /s/, /t/, /d/, /k/ — đây là lỗi phổ biến của người Việt.\n"
                "- Dùng nhại lại (shadowing): nghe một câu, nói ngay theo, lặp lại 5 lần với tốc độ tăng dần.")


# =========================================================
# 19. TIẾN ĐỘ
# =========================================================

def page_progress():
    u = st.session_state["user"]
    st.title("📊 Tiến độ học tập")
    hist = u["history"]
    done, total, frac = overall_completion()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Hoàn thành", f"{done}/{total}", f"{frac * 100:.0f}%")
    c2.metric("Lượt luyện tập", len(hist))
    c3.metric("Điểm trung bình", f"{(sum(h['pct'] for h in hist) / len(hist)) if hist else 0:.1f}%")
    c4.metric("Chuỗi ngày học", f"{compute_streak(hist)} ngày")
    st.progress(min(frac, 1.0))

    df = pd.DataFrame(hist)
    rows = []
    for s in SKILLS:
        d, t = completion(s)
        sub = df[df["skill"] == s] if not df.empty else df
        rows.append({"Kỹ năng": SKILL_LABEL[s], "Đã hoàn thành": f"{d}/{t}", "% hoàn thành": round(d / t * 100, 0) if t else 0,
                     "Số lượt": 0 if df.empty else len(sub), "Điểm TB (%)": 0 if df.empty or sub.empty else round(sub["pct"].mean(), 1)})
    sk = pd.DataFrame(rows)
    st.subheader("Theo kỹ năng")
    st.dataframe(sk, hide_index=True)
    st.bar_chart(sk.set_index("Kỹ năng")[["% hoàn thành", "Điểm TB (%)"]])

    if not df.empty:
        st.subheader("Điểm theo thời gian")
        st.line_chart(df["pct"])

    ts = u["topic_stats"]
    if ts:
        st.subheader("Độ chính xác theo chủ đề ngữ pháp")
        g = pd.DataFrame([{"Chủ đề": GRAMMAR[k]["title"], "Đúng": v[0], "Tổng": v[1], "Tỷ lệ (%)": round(v[0] / v[1] * 100, 1)}
                          for k, v in ts.items() if k in GRAMMAR and v[1]])
        if not g.empty:
            st.dataframe(g.sort_values("Tỷ lệ (%)"), hide_index=True)
            st.bar_chart(g.set_index("Chủ đề")["Tỷ lệ (%)"])
    if u["notebook"]:
        st.warning(f"📕 Sổ lỗi sai còn {len(u['notebook'])} câu — vào mục Kiểm tra ngữ pháp → Sổ lỗi sai để ôn.")

    if not df.empty:
        st.subheader("Lịch sử luyện tập")
        view = df.rename(columns={"time": "Thời gian", "skill": "Kỹ năng", "activity": "Hoạt động", "score": "Điểm",
                                  "total": "Tổng", "pct": "Tỷ lệ (%)"})
        view["Kỹ năng"] = view["Kỹ năng"].map(SKILL_LABEL).fillna(view["Kỹ năng"])
        st.dataframe(view.iloc[::-1], hide_index=True)

    st.subheader("💾 Sao lưu & khôi phục")
    stamp = datetime.now().strftime("%Y%m%d")
    d1, d2, d3 = st.columns(3)
    d1.download_button("📥 Tiến độ (.json)", data=json.dumps(u, ensure_ascii=False, indent=1).encode("utf-8"),
                       file_name=f"progress_{stamp}.json", mime="application/json")
    if not df.empty:
        buf = io.BytesIO()
        try:
            with pd.ExcelWriter(buf, engine="openpyxl") as w:
                df.to_excel(w, index=False, sheet_name="Lịch sử")
                sk.to_excel(w, index=False, sheet_name="Tổng hợp")
            d2.download_button("📥 Báo cáo Excel", data=buf.getvalue(), file_name=f"english_progress_{stamp}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        except Exception:
            pass
        d3.download_button("📥 Lịch sử (.csv)", data=df.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"history_{stamp}.csv", mime="text/csv")
    up = st.file_uploader("Khôi phục từ tệp tiến độ (.json)", type=["json"], key="restore_in_app")
    if up is not None and st.button("♻️ Khôi phục (ghi đè hồ sơ hiện tại)"):
        try:
            data = json.load(up)
            data["name"] = u["name"]
            restore_user(data)
            st.rerun()
        except Exception as e:
            st.error(f"Tệp không hợp lệ: {e}")

    with st.expander("⚠️ Xoá toàn bộ tiến độ"):
        if st.checkbox("Tôi hiểu thao tác này không thể hoàn tác") and st.button("🗑️ Xoá tiến độ"):
            u.update({"history": [], "completed": {s: [] for s in SKILLS}, "topic_stats": {}, "notebook": []})
            save_user()
            st.rerun()


# =========================================================
# 20. TRỢ LÝ AI & NGUỒN NGOÀI
# =========================================================

RESOURCES = [
    ("British Council LearnEnglish", "https://learnenglish.britishcouncil.org/", "Nghe, đọc, ngữ pháp theo trình độ"),
    ("BBC Learning English", "https://www.bbc.co.uk/learningenglish", "Bài nghe, từ vựng, ngữ pháp"),
    ("VOA Learning English", "https://learningenglish.voanews.com/", "Tin tức tốc độ chậm, có transcript"),
    ("Cambridge Dictionary", "https://dictionary.cambridge.org/", "Từ điển, phát âm Anh - Mỹ"),
    ("Oxford Learner's Dictionaries", "https://www.oxfordlearnersdictionaries.com/", "Từ điển, ví dụ, collocations"),
    ("TED Talks", "https://www.ted.com/talks", "Bài nói có phụ đề, luyện nghe nâng cao"),
    ("Google Dịch", "https://translate.google.com/?sl=en&tl=vi&op=translate", "Dịch nhanh Anh - Việt"),
    ("ChatGPT", "https://chatgpt.com/", "Trợ lý AI của OpenAI"),
    ("Gemini", "https://gemini.google.com/", "Trợ lý AI của Google"),
    ("Claude", "https://claude.ai/", "Trợ lý AI của Anthropic"),
]


def page_ai():
    u = st.session_state["user"]
    st.title("🤖 Trợ lý AI & Nguồn ngoài")
    mode = st.radio("Chức năng", ["💬 Hỏi đáp AI", "⚖️ So sánh ChatGPT • Gemini • Claude", "🔤 Tra từ điển", "▶️ YouTube & Google"],
                    horizontal=True)
    if mode.startswith("💬"):
        kind = st.selectbox("Nhu cầu", ["Giải thích ngữ pháp", "Sửa câu", "Giải thích từ vựng", "Dịch Anh ↔ Việt",
                                        "Nhận xét bài viết", "Luyện TOEIC / IELTS"])
        text = st.text_area("Nhập câu hỏi hoặc nội dung tiếng Anh", height=170,
                            placeholder="Ví dụ: Giải thích sự khác nhau giữa 'despite' và 'although'")
        if st.button("Gửi cho AI", disabled=not ai_ready()) and text.strip():
            ai_show(f"Learner level: {u['level']}\nRequest: {kind}\n\nInput:\n{text}\n\nHãy giải thích rõ ràng, chính xác; phân tích "
                    "cấu trúc/thì và lý do; nêu lỗi thường gặp; cho ít nhất 3 ví dụ (có dịch tiếng Việt); kết thúc bằng 1 bài tập nhỏ có đáp án.",
                    title="Kết quả phân tích")
        if not ai_ready():
            st.warning("Chưa có API key. Mở thanh bên → Cài đặt AI.")
    elif mode.startswith("⚖️"):
        text = st.text_area("Câu hỏi gửi cho nhiều AI", height=120, value="Phân biệt 'have been to' và 'have gone to'.")
        provs = available_providers()
        st.caption("Đang có key cho: " + (", ".join(PROVIDERS[p]["label"] for p in provs) or "chưa có"))
        if st.button("Hỏi tất cả", disabled=not provs) and text.strip():
            cols = st.columns(len(provs))
            for col, p in zip(cols, provs):
                with col:
                    st.markdown(f"**{PROVIDERS[p]['label']}**")
                    with st.spinner("..."):
                        t, err = ask_ai(text, provider=p)
                    st.error(err) if err else st.markdown(t)
        if len(provs) < 2:
            st.info("Nhập key của ít nhất 2 nhà cung cấp để so sánh câu trả lời cạnh nhau.")
    elif mode.startswith("🔤"):
        dictionary_widget("hub")
    else:
        q = st.text_input("Chủ đề cần tìm", value="TOEIC grammar")
        skill = st.selectbox("Kỹ năng", ["listening practice", "speaking practice", "grammar lesson", "reading practice",
                                         "vocabulary", "TOEIC tips", "IELTS tips"])
        full = f"{q} {skill} {u['level']}"
        st.markdown(f"- [▶️ YouTube: {full}]({yt_search_url(full)})\n"
                    f"- [🔎 Google: {full}]({google_search_url(full)})\n"
                    f"- [🖼️ Google Hình ảnh]({'https://www.google.com/search?tbm=isch&q=' + quote_plus(q)})\n"
                    f"- [📚 Google Scholar]({'https://scholar.google.com/scholar?q=' + quote_plus(q)})")
        url = st.text_input("Dán liên kết video YouTube để xem ngay")
        if youtube_id(url):
            st.video(url)
        st.subheader("Trang học tập hữu ích")
        for name, link, note in RESOURCES:
            st.markdown(f"- [{name}]({link}) — {note}")


# =========================================================
# 21. ĐIỂM VÀO CHƯƠNG TRÌNH
# =========================================================

def main():
    if "user" not in st.session_state:
        page_welcome()
        return
    menu = sidebar()
    u = st.session_state["user"]
    if u.get("last_menu") != menu:
        u["last_menu"] = menu
        save_user()
    pages = {MENU_HOME: page_home, MENU_GRAMMAR: page_grammar, MENU_WRITING: page_writing,
             MENU_LISTENING: page_listening, MENU_READING: page_reading, MENU_SPEAKING: page_speaking,
             MENU_PROGRESS: page_progress, MENU_AI: page_ai}
    pages[menu]()
    st.markdown("---")
    st.markdown('<div style="text-align:center;color:gray;">English Learning Academy · Ngữ pháp - Writing - Listening - '
                'Reading - Speaking</div>', unsafe_allow_html=True)


main()
