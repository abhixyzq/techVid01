# TechVid01 · हिंदी टेक बुलेटिन

[वीडियो और रन देखें](https://github.com/abhixyzq/techVid01/actions/workflows/news.yml) · [चैनल की अनुमति जोड़ें](https://github.com/abhixyzq/techVid01/settings/secrets/actions)

हर दिन दो छोटे हिंदी बुलेटिन बनाने के लिए GitHub Actions का इस्तेमाल होता है। किसी paid AI key की ज़रूरत नहीं है। YouTube की अनुमति मिलने तक सिर्फ़ preview बनता है।

| संस्करण | तैयारी शुरू (IST) | YouTube पर रिलीज़ (IST) |
| --- | --- | --- |
| सुबह | 7:15 | 8:00 |
| शाम | 17:15 | 18:00 |

### पहले वीडियो देखें

**Actions → Hindi tech news → Run workflow** खोलें। `main` पर `preview`, `morning` या `evening` चुनें। तीनों विकल्प सिर्फ़ preview बनाते हैं। सफल रन में नीचे **Artifacts → tech-news-…** से ZIP डाउनलोड करें। इसमें `news.mp4`, पहली स्लाइड `0.png`, स्क्रिप्ट `script.txt`, खबरों के लिंक `sources.txt` और YouTube के लिए `metadata.json` मिलेंगे। फ़ाइलें सात दिन तक उपलब्ध रहती हैं। इस public repository के logs और artifacts में सिर्फ़ सार्वजनिक सामग्री रखें।

### बुलेटिन कैसे बनता है

1. [feeds.py](feeds.py) ABP Live के [टेक और गैजेट्स RSS](https://www.abplive.com/rss) और Google News में चुने गए हिंदी प्रकाशकों से पिछले 24 घंटे की खबरें लेता है। फ़िल्टर तारीख, हिंदी अक्षर, टेक शब्द, विज्ञापन के संकेत और मिलती-जुलती सुर्खियाँ जाँचते हैं। अधिकतम पाँच खबरें चुनी जाती हैं। कोई खबर न मिले तो रन रुकता है।
2. [news.py](news.py) स्रोत और हिंदी सुर्खियाँ जोड़ता है। जहाँ उपलब्ध हो वहाँ फ़ीड के छोटे परिचय का पहला वाक्य भी शामिल हो सकता है। यह सुर्खियों का बुलेटिन है। फ़िल्टर दावों की स्वतंत्र पुष्टि नहीं करते। चैनल जोड़ने से पहले नमूना, उच्चारण और स्रोतों के उपयोग की शर्तें जाँचें।
3. [render.py](render.py) 1280×720 की स्लाइड और सिंथेटिक हिंदी आवाज़ बनाता है। Edge TTS को सिर्फ़ सार्वजनिक स्क्रिप्ट भेजी जाती है। सेवा न चले तो पूरा बुलेटिन eSpeak NG की ऑफलाइन आवाज़ में बनता है। इसकी आवाज़ अधिक मशीनी हो सकती है। FFmpeg वीडियो को decode करता है और FFprobe ऑडियो व वीडियो की अवधि और format जाँचता है।
4. [publishing.py](publishing.py) निर्धारित रन में चैनल की पहचान और पिछले 50 uploads देखता है। वही edition दिखे तो upload रोकता है। पुराने लिंक और मिलती सुर्खियाँ छाँटता है। अलग शब्दों में आई खबर फिर भी दोहराई जा सकती है। वीडियो पहले private रहता है और YouTube का [publishAt](https://developers.google.com/youtube/v3/docs/videos#status.publishAt) रिलीज़ का समय तय करता है।

### अपना चैनल जोड़ें

**Secret जोड़ते ही अगला निर्धारित रन अपने आप सार्वजनिक रिलीज़ की कोशिश करेगा।** इसका असर समझने के लिए पहले preview देख लें। केवल API key से upload नहीं होता।

1. [Google Cloud](https://console.cloud.google.com/apis/library/youtube.googleapis.com) में प्रोजेक्ट चुनें और YouTube Data API v3 चालू करें। [Google Auth Platform](https://console.cloud.google.com/auth/clients) में consent screen सेट करें। Testing मोड में अपना Google खाता test users में जोड़ें। **Desktop app** का OAuth client बनाएँ और JSON डाउनलोड करें।
2. अपने कंप्यूटर पर repository की कॉपी खोलें। डाउनलोड की JSON का नाम `client_secret.json` रखें और उसे `authorize.py` के पास रखें। Windows PowerShell में इसी फ़ोल्डर से चलाएँ।

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe authorize.py
```

3. Google पर अपने चैनल वाले खाते से login करें। `youtube.upload` वीडियो डालने के लिए है और `youtube.readonly` चैनल व पिछली वीडियो देखने के लिए है। सही चैनल का नाम व ID देखकर `YES` लिखें। इससे इसी फ़ोल्डर में `youtube_token.json` बनेगी।
4. [GitHub Actions secrets](https://github.com/abhixyzq/techVid01/settings/secrets/actions) में **New repository secret** खोलें। नाम `YOUTUBE_TOKEN_JSON` और value में पूरी `youtube_token.json` का टेक्स्ट रखें। दोनों JSON निजी रखें। उन्हें चैट, GitHub फ़ाइल, issue या workflow input में न डालें।
5. अगले निर्धारित रन के बाद YouTube Studio में वीडियो, audience setting और schedule देखें। चैनल पर अपने दर्शकों के मुताबिक audience defaults सेट करें। स्वचालित upload रोकने के लिए यह secret हटाएँ। पहले से scheduled वीडियो को YouTube Studio में अलग से संभालें।

### समस्या आने पर

- GitHub का [schedule देर से या कभी छूट भी सकता है](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows)। रिलीज़ में पाँच मिनट या कम बचे हों तो नया upload रुकता है। API quota, feed या YouTube processing की वजह से भी समय बदल सकता है।
- OAuth token expire या revoke होने पर फिर से `authorize.py` चलाकर secret बदलें। Testing मोड में token जल्दी expire हो सकता है। [Google की OAuth गाइड](https://developers.google.com/youtube/v3/guides/authentication) देखें।
- किसी upload में network error आए तो पहले Studio देखें। नया वीडियो सूची में आने में समय लग सकता है। पुराने रन को बार-बार शुरू करने से duplicate बन सकता है।
- कोड बदलने पर `python -m unittest -v` से समय, पुरानी खबरें, duplicate और YouTube request के परीक्षण बिना असली upload के चलते हैं। वीडियो बनाने के लिए Ubuntu में FFmpeg, fonts-noto-core और espeak-ng चाहिए। `python news.py` स्थानीय preview बनाता है।
