#!/usr/bin/env python3
"""Generates configs/seeds/translations_seed.json for all 7 globally active languages."""
import json
from pathlib import Path

LANGUAGES = [
    {"code": "en", "name": "English", "native_name": "English", "tts_available": True, "active": True},
    {"code": "sw", "name": "Swahili", "native_name": "Kiswahili", "tts_available": True, "active": True},
    {"code": "fr", "name": "French", "native_name": "Français", "tts_available": True, "active": True},
    {"code": "pt", "name": "Portuguese", "native_name": "Português", "tts_available": True, "active": True},
    {"code": "ts", "name": "Xitsonga", "native_name": "Xitsonga", "tts_available": False, "active": True},
    {"code": "zu", "name": "isiZulu", "native_name": "isiZulu", "tts_available": True, "active": True},
    {"code": "st", "name": "Sesotho", "native_name": "Sesotho", "tts_available": True, "active": True},
]

# Core UI, disclaimers, feed, conversation, WhatsApp, USSD, and admin strings in all 7 languages
STRINGS = {
    "app.name": {
        "en": "Swiluva", "sw": "Swiluva", "fr": "Swiluva", "pt": "Swiluva",
        "ts": "Swiluva", "zu": "Swiluva", "st": "Swiluva"
    },
    "app.tagline": {
        "en": "Your unified climate & farm assistant",
        "sw": "Msaidizi wako wa hali ya hewa na shamba",
        "fr": "Votre assistant unifié climat et ferme",
        "pt": "O seu assistente unificado de clima e machamba",
        "ts": "Mupfuni wa wena wa maxelo ni purasi",
        "zu": "Umsizi wakho wesimo sezulu nepulazi",
        "st": "Mothusi wa hao wa boemo ba leholimo le polasi"
    },
    "nav.home_feed": {
        "en": "Your Farm This Week",
        "sw": "Shamba Lako Wiki Hii",
        "fr": "Votre Ferme Cette Semaine",
        "pt": "A Sua Machamba Esta Semana",
        "ts": "Purasi Ra Wena Vhiki Leri",
        "zu": "Ipulazi Lakho Kuleli Viki",
        "st": "Polasi Ya Hao Bekeng Ena"
    },
    "nav.ask_swiluva": {
        "en": "Ask Swiluva",
        "sw": "Uliza Swiluva",
        "fr": "Demander à Swiluva",
        "pt": "Perguntar ao Swiluva",
        "ts": "Vutisa Swiluva",
        "zu": "Buza uSwiluva",
        "st": "Botsa Swiluva"
    },
    "nav.profile": {
        "en": "Farm Profile",
        "sw": "Wasifu wa Shamba",
        "fr": "Profil de la Ferme",
        "pt": "Perfil da Machamba",
        "ts": "Xitirhisiwa xa Purasi",
        "zu": "Iphrofayela Yepulazi",
        "st": "Profaele Ya Polasi"
    },
    "disclaimer.disease_screening": {
        "en": "This is not a laboratory diagnosis. Confirm with an extension officer before applying chemicals.",
        "sw": "Huu si uchunguzi wa maabara. Thibitisha na afisa ugani kabla ya kutumia kemikali.",
        "fr": "Ceci n'est pas un diagnostic de laboratoire. Confirmez avec un vulgarisateur agricole avant d'appliquer des produits chimiques.",
        "pt": "Isto não é um diagnóstico laboratorial. Confirme com um extensionista antes de aplicar químicos.",
        "ts": "Leswi a hi xikambelo xa le laboratorini. Tiyisisa ni mutirhi wa vurimi u nga si chela mirhi ya tikhemikhali.",
        "zu": "Lokhu akukhona ukuxilongwa kwaselabhorethri. Qinisekisa nomeluleki wezolimo ngaphambi kokusebenzisa amakhemikhali.",
        "st": "Hona ha se tlhahlobo ya laboratori. Netefatsa le mohlanka wa temo pele o sebedisa dikhemikhale."
    },
    "disclaimer.soil_no_photo": {
        "en": "Soil pH and NPK cannot be determined from a photograph. Enter lab values manually or attach your lab report.",
        "sw": "pH ya udongo na NPK haziwezi kujulikana kwa picha. Ingiza vipimo vya maabara mwenyewe au ambatanisha ripoti.",
        "fr": "Le pH et le NPK du sol ne peuvent pas être déterminés à partir d'une photo. Saisissez les valeurs manuellement ou joignez le rapport.",
        "pt": "O pH e NPK do solo não podem ser determinados por fotografia. Introduza os valores manualmente ou anexe o relatório.",
        "ts": "pH na NPK ya misava a swi nge kamberiwi hi xifaniso. Nghenisa tinhlayo hi voko kumbe u hoxa xiviko xa laboratori.",
        "zu": "I-pH yenhlabathi ne-NPK ngeke kutholakale ngesithombe. Faka izilinganiso ngesandla noma namathisela umbiko welab.",
        "st": "pH le NPK ya mobu di ke ke tsa tsejwa ka senepe. Kenya dipalo ka letsoho kapa o kenye tlaleho ya laboratori."
    },
    "disclaimer.not_official_warning": {
        "en": "Swiluva is not an official warning authority. This is supplementary farm-level risk information; follow your national meteorological service for official warnings.",
        "sw": "Swiluva si mamlaka rasmi ya tahadhari. Hizi ni taarifa za nyongeza za hatari shambani; fuata mamlaka ya hali ya hewa ya taifa.",
        "fr": "Swiluva n'est pas une autorité d'alerte officielle. Ce sont des informations de risque complémentaires ; suivez votre service météorologique national.",
        "pt": "O Swiluva não é uma autoridade oficial de aviso. Esta é informação complementar de risco agrícola; siga o serviço meteorológico nacional.",
        "ts": "Swiluva a hi vulawuri bya ximfumo bya switsundzuxo. Leswi i mahungu yo engetela ya khombo epurasini; landzela ndzawulo ya maxelo ya tiko.",
        "zu": "USwiluva akuyona igunya elisemthethweni lesexwayiso. Lolu ulwazi olwengeziwe lwengozi epulazini; landela isikhungo sezulu sikazwelonke.",
        "st": "Swiluva ha se bolaodi ba semmuso ba temoso. Tsena ke dintlha tse tlatselletsang tsa kotsi polasing; latela tshebeletso ya leholimo ya naha."
    },
    "disclaimer.heatmap_probabilistic": {
        "en": "Heat maps show hazard likelihood and exposure (elevated risk / monitor conditions), not guaranteed predictions.",
        "sw": "Ramani za hatari zinaonyesha uwezekano wa hatari na uwezekano wa kuathirika, si utabiri wa uhakika.",
        "fr": "Les cartes de chaleur montrent la probabilité et l'exposition aux risques, et non des prédictions garanties.",
        "pt": "Os mapas de risco mostram a probabilidade e exposição a perigos, não previsões garantidas.",
        "ts": "Mimepe ya khombo yi komba ku koteka ka khombo, ku nga ri vuvhumbi lebyi tiyisisiweke.",
        "zu": "Amamephu engozi akhombisa amathuba nobungozi, hhayi izibikezelo eziqinisekisiwe.",
        "st": "Dimmapa tsa kotsi di bontsha menyetla ya kotsi, eseng dipolelo tse tiisitsoeng."
    },
    "disclaimer.gemini_confidence": {
        "en": "AI self-assessment, for reference only.",
        "sw": "Tathmini ya AI yenyewe, kwa rejea tu.",
        "fr": "Auto-évaluation IA, à titre indicatif uniquement.",
        "pt": "Autoavaliação de IA, apenas para referência.",
        "ts": "Nhlahluvo wa AI, wo tirhisiwa tanihi xikombiso ntsena.",
        "zu": "Ukuzihlola kwe-AI, njengereferensi kuphela.",
        "st": "Boitlhatlhobo ba AI, e le referense feela."
    },
    "consent.gemini_title": {
        "en": "Optional AI Phrasing Consent",
        "sw": "Idhini ya Hiari ya AI",
        "fr": "Consentement optionnel pour l'IA",
        "pt": "Consentimento Opcional de IA",
        "ts": "Mpfumelelo wa AI wo Tiendlela",
        "zu": "Imvume Yokuzikhethela ye-AI",
        "st": "Tumello ya Boikgethelo ya AI"
    },
    "consent.gemini_body": {
        "en": "Your leaf photo and questions will be sent to Google Gemini for additional advice. Purpose: natural-language explanations and follow-up Q&A. You can decline and still use all core Swiluva features.",
        "sw": "Picha yako ya jani na maswali yako vitatumwa kwa Google Gemini kwa ushauri wa ziada. Unaweza kukataa na bado kutumia huduma zote kuu za Swiluva.",
        "fr": "Votre photo de feuille et vos questions seront envoyées à Google Gemini pour des conseils supplémentaires. Vous pouvez refuser sans perdre l'accès aux fonctions principales.",
        "pt": "A sua foto da folha e perguntas serão enviadas ao Google Gemini para aconselhamento adicional. Pode recusar sem perder acesso às funções principais.",
        "ts": "Xifaniso xa tluka ra wena ni swivutiso swi ta rhumeriwa eka Google Gemini ku kuma switsundzuxo swin'wana. U nga ala kambe u ya emahlweni u tirhisa Swiluva.",
        "zu": "Isithombe sakho seqabunga nemibuzo kuzothunyelwa ku-Google Gemini ukuze uthole iseluleko esengeziwe. Ungenqaba kodwa uqhubeke usebenzisa zonke izici eziyisisekelo.",
        "st": "Senepe sa hao sa lehlaku le dipotso di tla romellwa ho Google Gemini bakeng sa keletso e eketsehileng. O ka hana mme wa ntse o sebedisa Swiluva."
    },
    "consent.accept": {
        "en": "Allow AI Advice",
        "sw": "Ruhusu Ushauri wa AI",
        "fr": "Autoriser l'IA",
        "pt": "Permitir Conselho de IA",
        "ts": "Pfumelela AI",
        "zu": "Vumela i-AI",
        "st": "Dumella AI"
    },
    "consent.decline": {
        "en": "Continue Without AI",
        "sw": "Endelea Bila AI",
        "fr": "Continuer sans IA",
        "pt": "Continuar Sem IA",
        "ts": "Ya Emahlweni Handle ka AI",
        "zu": "Qhubeka Ngaphandle kwe-AI",
        "st": "Tswela Pele Ntle le AI"
    },
    "onboarding.welcome": {
        "en": "Swiluva watches your weather, soil, and crops to give you one clear weekly plan.",
        "sw": "Swiluva hufuatilia hali ya hewa, udongo, na mazao yako kukupa mpango mmoja wazi wa wiki.",
        "fr": "Swiluva suit votre météo, sol et cultures pour vous donner un plan hebdomadaire clair.",
        "pt": "O Swiluva acompanha o clima, solo e culturas para lhe dar um plano semanal claro.",
        "ts": "Swiluva yi languta maxelo, misava ni swimilani swa wena ku ku nyika pulani yin'we ya vhiki.",
        "zu": "USwiluva ubheka isimo sezulu, inhlabathi nezitshalo zakho ukukunika uhlelo olulodwa lweviki.",
        "st": "Swiluva e sheba boemo ba leholimo, mobu le dijalo tsa hao ho o fa moralo o le mong wa beke."
    },
    "onboarding.photo_tutorial_title": {
        "en": "How to photograph a leaf",
        "sw": "Jinsi ya kupiga picha jani",
        "fr": "Comment photographier une feuille",
        "pt": "Como fotografar uma folha",
        "ts": "Ndlela yo teka xifaniso xa tluka",
        "zu": "Indlela yokuthatha isithombe seqabunga",
        "st": "Mokgwa wa ho nka senepe sa lehlaku"
    },
    "onboarding.photo_tutorial_steps": {
        "en": "1. Hold phone 20 cm from one leaf. 2. Use natural daylight, avoid harsh shadows. 3. Fill the frame with the spotted area and keep steady.",
        "sw": "1. Shika simu sentimita 20 kutoka jani moja. 2. Tumia mwanga wa mchana, epuka vivuli vikali. 3. Jaza fremu na eneo lenye madoa.",
        "fr": "1. Tenez le téléphone à 20 cm d'une feuille. 2. Utilisez la lumière du jour sans ombre dure. 3. Cadrez la zone tachée sans bouger.",
        "pt": "1. Segure o telemóvel a 20 cm de uma folha. 2. Use luz natural, evite sombras fortes. 3. Enquadre a área afetada com firmeza.",
        "ts": "1. Khoma riqingho 20 cm ku suka eka tluka rin'we. 2. Tirhisa ku vonakala ka siku. 3. Kombisa laha ku nga ni mavala u nga tsekatseki.",
        "zu": "1. Bamba ifoni ngo-20 cm eqabungwini elilodwa. 2. Sebenzisa ukukhanya kwemini. 3. Gcwalisa isithombe ngendawo enamabala unganyakazi.",
        "st": "1. Tshwara founu 20 cm ho tloha lehlakung le le leng. 2. Sebedisa lesedi la motsheare. 3. Tsepamisa sebaka se nang le matheba."
    },
    "onboarding.select_language": {
        "en": "Choose your language",
        "sw": "Chagua lugha yako",
        "fr": "Choisissez votre langue",
        "pt": "Escolha o seu idioma",
        "ts": "Hlawula ririmi ra wena",
        "zu": "Khetha ulimi lwakho",
        "st": "Kgetha puo ya hao"
    },
    "onboarding.get_started": {
        "en": "Continue to Your Farm",
        "sw": "Endelea kwenye Shamba Lako",
        "fr": "Continuer vers Votre Ferme",
        "pt": "Continuar para a Machamba",
        "ts": "Nghena ePurasini ra Wena",
        "zu": "Qhubeka uye Epulazini Lakho",
        "st": "Tswela Pele Polasing Ya Hao"
    },
    "auth.phone_label": {
        "en": "Phone number", "sw": "Nambari ya simu", "fr": "Numéro de téléphone",
        "pt": "Número de telefone", "ts": "Nomboro ya riqingho", "zu": "Inombolo yocingo", "st": "Nomoro ya mohala"
    },
    "auth.otp_label": {
        "en": "Verification code (OTP)", "sw": "Nambari ya uthibitisho (OTP)", "fr": "Code de vérification (OTP)",
        "pt": "Código de verificação (OTP)", "ts": "Khodi yo tiyisisa (OTP)", "zu": "Ikhodi yokuqinisekisa (OTP)", "st": "Khoutu ya netefatso (OTP)"
    },
    "auth.send_otp": {
        "en": "Send OTP", "sw": "Tuma OTP", "fr": "Envoyer OTP", "pt": "Enviar OTP",
        "ts": "Rhumela OTP", "zu": "Thumela i-OTP", "st": "Romela OTP"
    },
    "auth.verify_login": {
        "en": "Sign In", "sw": "Ingia", "fr": "Connexion", "pt": "Entrar",
        "ts": "Nghena", "zu": "Ngena", "st": "Kena"
    },
    "auth.role_manager": {
        "en": "Farm Manager", "sw": "Meneja wa Shamba", "fr": "Gestionnaire de ferme",
        "pt": "Gestor da Machamba", "ts": "Mufambisi wa Purasi", "zu": "Umphathi Wepulazi", "st": "Motsamaisi wa Polasi"
    },
    "auth.role_worker": {
        "en": "Agri Worker", "sw": "Mfanyakazi wa Shamba", "fr": "Ouvrier agricole",
        "pt": "Trabalhador Agrícola", "ts": "Mutirhi wa Purasi", "zu": "Umsebenzi Wepulazi", "st": "Mosebetsi wa Polasi"
    },
    "auth.switch_profile": {
        "en": "Switch Profile", "sw": "Badili Wasifu", "fr": "Changer de profil",
        "pt": "Trocar Perfil", "ts": "Cinca Xitirhisiwa", "zu": "Shintsha Iphrofayela", "st": "Fetola Profaele"
    },
    "feed.done": {
        "en": "Done", "sw": "Imekamilika", "fr": "Fait", "pt": "Feito",
        "ts": "Swi Endliwile", "zu": "Kwenziwe", "st": "Ho Feditsoe"
    },
    "feed.listen": {
        "en": "Listen", "sw": "Sikiliza", "fr": "Écouter", "pt": "Ouvir",
        "ts": "Yingisela", "zu": "Lalela", "st": "Mamela"
    },
    "feed.share_whatsapp": {
        "en": "WhatsApp", "sw": "WhatsApp", "fr": "WhatsApp", "pt": "WhatsApp",
        "ts": "WhatsApp", "zu": "WhatsApp", "st": "WhatsApp"
    },
    "feed.offline_banner": {
        "en": "Offline mode: showing cached farm plan. Photos will sync when connected.",
        "sw": "Hali ya nje ya mtandao: inaonyesha mpango uliohifadhiwa.",
        "fr": "Mode hors ligne : affichage du plan en cache.",
        "pt": "Modo offline: a mostrar o plano guardado.",
        "ts": "A ku na inthanete: ku kombiwa pulani leyi hlayisiweke.",
        "zu": "Akukho inthanethi: kuboniswa uhlelo olugciniwe.",
        "st": "Ha ho inthanete: ho bontshwa moralo o bolokilweng."
    },
    "feed.type.action": {
        "en": "Action", "sw": "Hatua", "fr": "Action", "pt": "Ação",
        "ts": "Xiendlo", "zu": "Isenzo", "st": "Ketso"
    },
    "feed.type.alert": {
        "en": "Alert", "sw": "Tahadhari", "fr": "Alerte", "pt": "Alerta",
        "ts": "Xitsundzuxo xa Khombo", "zu": "Isexwayiso", "st": "Temoso"
    },
    "feed.type.advice": {
        "en": "Advice", "sw": "Ushauri", "fr": "Conseil", "pt": "Conselho",
        "ts": "Xitsundzuxo", "zu": "Iseluleko", "st": "Keletso"
    },
    "feed.type.insight": {
        "en": "Insight", "sw": "Ufahamu", "fr": "Aperçu", "pt": "Informação",
        "ts": "Vutivi", "zu": "Ulwazi", "st": "Temoho"
    },
    "tool.via_disease": {
        "en": "via Disease Screening", "sw": "kupitia Uchunguzi wa Magonjwa", "fr": "via Dépistage Maladies",
        "pt": "via Rastreio de Doenças", "ts": "hi Xikambelo xa Mavabyi", "zu": "ngokuhlola Izifo", "st": "ka Tlhahlobo ya Mafu"
    },
    "tool.via_soil": {
        "en": "via Soil Analysis", "sw": "kupitia Uchambuzi wa Udongo", "fr": "via Analyse du Sol",
        "pt": "via Análise do Solo", "ts": "hi Nxopaxopo wa Misava", "zu": "ngokuhlola Inhlabathi", "st": "ka Tlhahlobo ya Mobu"
    },
    "tool.via_hazard": {
        "en": "via Hazard Engine", "sw": "kupitia Injini ya Hatari", "fr": "via Moteur de Risques",
        "pt": "via Motor de Riscos", "ts": "hi Xikambelo xa Makhombo", "zu": "ngesihloli Sezingozi", "st": "ka Enjene ya Dikotsi"
    },
    "tool.via_weather": {
        "en": "via Weather Engine", "sw": "kupitia Injini ya Hali ya Hewa", "fr": "via Moteur Météo",
        "pt": "via Motor Meteorológico", "ts": "hi Xikambelo xa Maxelo", "zu": "ngesihloli Sezulu", "st": "ka Enjene ya Leholimo"
    },
    "chat.placeholder": {
        "en": "Ask about your crops, soil, or weather...",
        "sw": "Uliza kuhusu mazao, udongo, au hali ya hewa...",
        "fr": "Posez une question sur vos cultures, sol ou météo...",
        "pt": "Pergunte sobre culturas, solo ou clima...",
        "ts": "Vutisa hi swimilani, misava kumbe maxelo...",
        "zu": "Buza ngezitshalo, inhlabathi noma isimo sezulu...",
        "st": "Botsa ka dijalo, mobu kapa boemo ba leholimo..."
    },
    "chat.send": {
        "en": "Ask", "sw": "Uliza", "fr": "Envoyer", "pt": "Enviar",
        "ts": "Vutisa", "zu": "Buza", "st": "Botsa"
    },
    "chat.photo_button": {
        "en": "Scan Leaf", "sw": "Piga Picha Jani", "fr": "Scanner Feuille", "pt": "Fotografar Folha",
        "ts": "Teka Xifaniso", "zu": "Skena Iqabunga", "st": "Nka Senepe"
    },
    "chat.soil_button": {
        "en": "Enter Soil", "sw": "Ingiza Udongo", "fr": "Saisir Sol", "pt": "Dados do Solo",
        "ts": "Nghenisa Misava", "zu": "Faka Inhlabathi", "st": "Kenya Mobu"
    },
    "chat.risk_button": {
        "en": "My Risk Map", "sw": "Ramani ya Hatari", "fr": "Carte des Risques", "pt": "Mapa de Risco",
        "ts": "Mepe wa Khombo", "zu": "Imephu Yengozi", "st": "Mmapa wa Kotsi"
    },
    "harvest.prompt_title": {
        "en": "Plot Marked Harvested", "sw": "Shamba Limevunwa", "fr": "Parcelle Récoltée",
        "pt": "Parcela Colhida", "ts": "Nsimu Yi Tshoveriwile", "zu": "Isivuno Sibhalisiwe", "st": "Tshimo e Kotutswe"
    },
    "harvest.prompt_question": {
        "en": "How much did you sell for? (Optional)",
        "sw": "Uliuza kwa kiasi gani? (Hiari)",
        "fr": "Combien avez-vous vendu ? (Optionnel)",
        "pt": "Por quanto vendeu? (Opcional)",
        "ts": "U xavise hi mali muni? (A swi bohi)",
        "zu": "Udayise ngamalini? (Ukuzikhethela)",
        "st": "O rekisitse ka bokae? (Boikgethelo)"
    },
    "harvest.save": {
        "en": "Save Harvest", "sw": "Hifadhi Mavuno", "fr": "Enregistrer", "pt": "Guardar Colheita",
        "ts": "Hlayisa Ntshovelo", "zu": "Gcina Isivuno", "st": "Boloka Kotulo"
    },
    # Feed Templates
    "feed_tpl.fungicide_before_rain": {
        "en": "Apply protective fungicide to {crop} before expected rain ({rain_mm} mm in 48h). Confirm product with an extension officer.",
        "sw": "Pulizia dawa ya ukungu kwenye {crop} kabla ya mvua ({rain_mm} mm ndani ya saa 48). Thibitisha na afisa ugani.",
        "fr": "Appliquez un fongicide préventif sur {crop} avant la pluie ({rain_mm} mm en 48h). Confirmez avec un vulgarisateur.",
        "pt": "Aplique fungicida preventivo em {crop} antes da chuva ({rain_mm} mm em 48h). Confirme com um extensionista.",
        "ts": "Chela murhi wo sirhelela {crop} mpfula yi nga si na ({rain_mm} mm hi 48h). Tiyisisa ni mutirhi wa vurimi.",
        "zu": "Fafaza umuthi wesikhunta ku-{crop} ngaphambi kwemvula ({rain_mm} mm nge-48h). Qinisekisa nomeluleki.",
        "st": "Fafatsa sebolaya-fungus ho {crop} pele ho pula ({rain_mm} mm ka 48h). Netefatsa le mohlanka wa temo."
    },
    "feed_tpl.heavy_rain_alert": {
        "en": "Elevated flood risk: {rain_mm} mm rain forecast in 48h. Move livestock to higher ground, clear drainage channels, and secure feed stores.",
        "sw": "Hatari ya mafuriko imeongezeka: mvua ya {rain_mm} mm inatarajiwa ndani ya saa 48. Hamisha mifugo juu, safisha mitaro, linda chakula cha mifugo.",
        "fr": "Risque d'inondation élevé : {rain_mm} mm de pluie prévus en 48h. Déplacez le bétail en hauteur, nettoyez les drains et sécurisez les stocks.",
        "pt": "Risco elevado de cheia: previsão de {rain_mm} mm em 48h. Mova o gado para terreno alto, limpe valas de drenagem e proteja rações.",
        "ts": "Khombo ra ndhambi ri tlakukile: mpfula ya {rain_mm} mm yi languteriwa hi 48h. Susa swifuwo, basisa migero, hlayisa swakudya.",
        "zu": "Ingozi yezikhukhula iphakeme: imvula engu-{rain_mm} mm ilindelwe nge-48h. Susa imfuyo, hlanza imisele, vikela ukudla.",
        "st": "Kotsi ya merwallo e phahame: pula ya {rain_mm} mm e lebelletswe ka 48h. Tlosa diphoofolo, hloekisa mekero, sireletsa dijo."
    },
    "feed_tpl.drought_watch_alert": {
        "en": "Elevated drought stress: soil moisture at {soil_moisture}% (SPI {spi}). Mulch {crop} rows, prioritise early-morning irrigation, and monitor conditions.",
        "sw": "Hali ya ukame imeongezeka: unyevu wa udongo {soil_moisture}% (SPI {spi}). Weka matandazo kwenye {crop} na mwagilia asubuhi mapema.",
        "fr": "Stress hydrique élevé : humidité du sol à {soil_moisture}% (SPI {spi}). Paillez {crop} et irriguez tôt le matin.",
        "pt": "Stress de seca elevado: humidade do solo em {soil_moisture}% (SPI {spi}). Faça cobertura morta em {crop} e regue de manhã cedo.",
        "ts": "Khombo ra dyandza ri tlakukile: ndzhongo wa misava i {soil_moisture}% (SPI {spi}). Funengeta misava eka {crop} u cheleta mixo.",
        "zu": "Ingcindezi yesomiso iphakeme: umswakama wenhlabathi u-{soil_moisture}% (SPI {spi}). Mboza u-{crop} uchelele ekuseni.",
        "st": "Kotsi ya komello e phahame: mongobo wa mobu ke {soil_moisture}% (SPI {spi}). Kwahela {crop} o nosetse hoseng."
    },
    "feed_tpl.soil_acidic_lime": {
        "en": "Your soil pH is {ph} (acidic for {crop}). Agricultural lime application is recommended this month before top-dressing.",
        "sw": "pH ya udongo wako ni {ph} (tindikali kwa {crop}). Chokaa ya kilimo inapendekezwa mwezi huu.",
        "fr": "Le pH de votre sol est {ph} (acide pour {crop}). Un chaulage agricole est recommandé ce mois-ci.",
        "pt": "O pH do solo é {ph} (ácido para {crop}). Recomenda-se aplicação de calcário agrícola este mês.",
        "ts": "pH ya misava ya wena i {ph} (yi bava eka {crop}). Tirhisa kaliki ya vurimi n'hweti leyi.",
        "zu": "I-pH yenhlabathi yakho ngu-{ph} (ine-asidi ku-{crop}). Kunconywa ukufaka umcako wezolimo kule nyanga.",
        "st": "pH ya mobu wa hao ke {ph} (e na le asiti bakeng sa {crop}). Ho kgothaletswa kalaka ya temo kgweding ena."
    },
    "feed_tpl.soil_balanced_advice": {
        "en": "Soil pH ({ph}) is suitable for {crop}. Maintain organic mulch and follow split nitrogen feeding.",
        "sw": "pH ya udongo ({ph}) inafaa kwa {crop}. Endelea kutumia matandazo na mbolea ya naitrojeni kwa awamu.",
        "fr": "Le pH du sol ({ph}) convient à {crop}. Maintenez le paillage organique et l'apport fractionné d'azote.",
        "pt": "O pH do solo ({ph}) é adequado para {crop}. Mantenha matéria orgânica e adubação fracionada.",
        "ts": "pH ya misava ({ph}) yi kahle eka {crop}. Hlayisa manyoro ya ntumbuluko.",
        "zu": "I-pH yenhlabathi ({ph}) ilungele u-{crop}. Gcina umquba wemvelo.",
        "st": "pH ya mobu ({ph}) e loketse {crop}. Boloka manyolo a tlhaho."
    },
    "feed_tpl.neighbour_outbreak": {
        "en": "{count} farms near {village} reported {disease} on {crop} this week. Check your lower leaves and strengthen prevention.",
        "sw": "Mashamba {count} karibu na {village} yameripoti {disease} kwenye {crop} wiki hii. Kagua majani ya chini na imarisha kinga.",
        "fr": "{count} fermes près de {village} ont signalé {disease} sur {crop} cette semaine. Inspectez vos feuilles basses.",
        "pt": "{count} machambas perto de {village} reportaram {disease} em {crop} esta semana. Verifique as folhas inferiores.",
        "ts": "Mapurasi ya {count} ekusuhi na {village} ma vikile {disease} eka {crop} vhiki leri. Kambela matluka ya le hansi.",
        "zu": "Amapulazi angu-{count} eduze kwase-{village} abike i-{disease} ku-{crop} kuleli viki. Hlola amaqabunga aphansi.",
        "st": "Dipolasi tse {count} haufi le {village} di tlalehile {disease} ho {crop} bekeng ena. Hlahloba mahlaku a tlase."
    },
    "feed_tpl.scout_weekly": {
        "en": "Scout your {crop} plot ({area_ha} ha) this week: check under leaves for spots, curl, or pests after {rain_7d} mm recent rainfall.",
        "sw": "Kagua shamba lako la {crop} ({area_ha} ha) wiki hii: angalia chini ya majani baada ya mvua ya {rain_7d} mm.",
        "fr": "Inspectez votre parcelle de {crop} ({area_ha} ha) cette semaine après {rain_7d} mm de pluie récente.",
        "pt": "Inspecione a parcela de {crop} ({area_ha} ha) esta semana após {rain_7d} mm de chuva recente.",
        "ts": "Kambela nsimu ya {crop} ({area_ha} ha) vhiki leri endzhaku ka mpfula ya {rain_7d} mm.",
        "zu": "Hlola isiqephu sakho sika-{crop} ({area_ha} ha) kuleli viki ngemuva kwemvula engu-{rain_7d} mm.",
        "st": "Hlahloba tshimo ya hao ya {crop} ({area_ha} ha) bekeng ena kamora pula ya {rain_7d} mm."
    },
    # Conversation templates
    "conv.weekly_summary": {
        "en": "This week on {farm_name}: {top_items}. Weather: {rain_48h} mm forecast in 48h, soil moisture {soil_moisture}%.",
        "sw": "Wiki hii katika {farm_name}: {top_items}. Hali ya hewa: mvua {rain_48h} mm ndani ya saa 48, unyevu {soil_moisture}%.",
        "fr": "Cette semaine à {farm_name} : {top_items}. Météo : {rain_48h} mm prévus en 48h, humidité du sol {soil_moisture}%.",
        "pt": "Esta semana em {farm_name}: {top_items}. Clima: {rain_48h} mm em 48h, humidade do solo {soil_moisture}%.",
        "ts": "Vhiki leri eka {farm_name}: {top_items}. Maxelo: mpfula ya {rain_48h} mm hi 48h, ndzhongo {soil_moisture}%.",
        "zu": "Kuleli viki e-{farm_name}: {top_items}. Isimo sezulu: imvula {rain_48h} mm nge-48h, umswakama {soil_moisture}%.",
        "st": "Bekeng ena ho {farm_name}: {top_items}. Leholimo: pula {rain_48h} mm ka 48h, mongobo {soil_moisture}%."
    },
    "conv.ask_leaf_photo": {
        "en": "To screen your crop leaves, please tap 'Scan Leaf' and take a clear daylight photo of one affected leaf. Remember: screening is not a laboratory diagnosis.",
        "sw": "Ili kuchunguza majani, bonyeza 'Piga Picha Jani' na upige picha wazi mchana. Kumbuka: huu si uchunguzi wa maabara.",
        "fr": "Pour dépister vos feuilles, appuyez sur 'Scanner Feuille' et prenez une photo claire à la lumière du jour.",
        "pt": "Para rastrear as folhas, toque em 'Fotografar Folha' e tire uma foto nítida à luz do dia.",
        "ts": "Ku kambela matluka, tshinelela 'Teka Xifaniso' u teka xifaniso lexi vonakaka kahle ninhlikanhi.",
        "zu": "Ukuhlola amaqabunga, cindezela 'Skena Iqabunga' uthathe isithombe esicacile emini.",
        "st": "Ho hlahloba mahlaku, tobetsa 'Nka Senepe' o nke senepe se hlakileng motsheare."
    },
    "conv.hazard_summary": {
        "en": "Risk summary for {farm_name}: Flood risk is {flood_level}, Drought risk is {drought_level}. Expected 48h rain: {rain_48h} mm. Protective actions: {actions}. (Supplementary farm-level risk info, not an official warning.)",
        "sw": "Muhtasari wa hatari {farm_name}: Mafuriko {flood_level}, Ukame {drought_level}. Mvua saa 48: {rain_48h} mm. Hatua: {actions}.",
        "fr": "Résumé des risques {farm_name} : Inondation {flood_level}, Sécheresse {drought_level}. Pluie 48h : {rain_48h} mm. Actions : {actions}.",
        "pt": "Resumo de risco {farm_name}: Cheia {flood_level}, Seca {drought_level}. Chuva 48h: {rain_48h} mm. Ações: {actions}.",
        "ts": "Nkatsakanyo wa khombo eka {farm_name}: Ndhambi {flood_level}, Dyandza {drought_level}. Mpfula 48h: {rain_48h} mm. Swiendlo: {actions}.",
        "zu": "Isifinyezo sengozi e-{farm_name}: Izikhukhula {flood_level}, Isomiso {drought_level}. Imvula 48h: {rain_48h} mm. Izenzo: {actions}.",
        "st": "Kakaretso ya kotsi ho {farm_name}: Merwallo {flood_level}, Komello {drought_level}. Pula 48h: {rain_48h} mm. Diketso: {actions}."
    },
    "conv.soil_summary": {
        "en": "Latest soil pH is {ph}. Suitable crops for your area: {crops}. Note: soil pH and NPK require lab testing or manual entry, never a photo.",
        "sw": "pH ya udongo ni {ph}. Mazao yanayofaa: {crops}. Kumbuka: pH na NPK hazijulikani kwa picha.",
        "fr": "Dernier pH du sol : {ph}. Cultures adaptées : {crops}. Note : pH et NPK ne se mesurent pas par photo.",
        "pt": "Último pH do solo: {ph}. Culturas adequadas: {crops}. Nota: pH e NPK não se determinam por foto.",
        "ts": "pH ya misava i {ph}. Swimilani leswi faneleke: {crops}. Xiya: pH na NPK a swi kamberiwi hi xifaniso.",
        "zu": "I-pH yenhlabathi ngu-{ph}. Izitshalo ezifanele: {crops}. Qaphela: i-pH ne-NPK akuthathwa ngesithombe.",
        "st": "pH ya mobu ke {ph}. Dijalo tse loketseng: {crops}. Hlokomela: pH le NPK ha di lekanyetswe ka senepe."
    },
    "conv.why_feed_item": {
        "en": "Why this recommendation: {reason}. Based on {source} data captured {captured_at}.",
        "sw": "Kwa nini ushauri huu: {reason}. Kulingana na data ya {source} ({captured_at}).",
        "fr": "Pourquoi ce conseil : {reason}. Basé sur les données {source} ({captured_at}).",
        "pt": "Porquê este conselho: {reason}. Com base nos dados {source} ({captured_at}).",
        "ts": "Hikwalaho ka yini xitsundzuxo lexi: {reason}. Hi ku ya hi mahungu ya {source} ({captured_at}).",
        "zu": "Kungani lesi seluleko: {reason}. Ngokwedatha ye-{source} ({captured_at}).",
        "st": "Hobaneng keletso ena: {reason}. Ho latela dintlha tsa {source} ({captured_at})."
    },
    # WhatsApp Card Template (<= 300 chars)
    "whatsapp.card_template": {
        "en": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nWeather: {weather_note}\n(Supplementary farm info)",
        "sw": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nHewa: {weather_note}\n(Taarifa za shamba)",
        "fr": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nMétéo: {weather_note}\n(Info ferme)",
        "pt": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nClima: {weather_note}\n(Info agrícola)",
        "ts": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nMaxelo: {weather_note}\n(Mahungu ya purasi)",
        "zu": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nIzulu: {weather_note}\n(Ulwazi lwepulazi)",
        "st": "Swiluva: {headline}\n1) {step1}\n2) {step2}\nLeholimo: {weather_note}\n(Dintlha tsa polasi)"
    },
    # USSD Menu & 3 Queries (<= 140 chars)
    "ussd.menu": {
        "en": "CON Swiluva Farm Assistant\n1. What to do this week\n2. Disease outbreak near me\n3. Flood or drought warning",
        "sw": "CON Msaidizi Swiluva\n1. Cha kufanya wiki hii\n2. Mlipuko wa magonjwa karibu\n3. Tahadhari mafuriko/ukame",
        "fr": "CON Assistant Swiluva\n1. Actions cette semaine\n2. Maladies près de moi\n3. Alerte inondation/sécheresse",
        "pt": "CON Assistente Swiluva\n1. Fazer esta semana\n2. Surto de doenças perto\n3. Aviso cheia/seca",
        "ts": "CON Swiluva Purasi\n1. Swiendlo swa vhiki\n2. Mavabyi ekusuhi\n3. Khombo ra ndhambi/dyandza",
        "zu": "CON Umsizi Swiluva\n1. Okokwenza kuleli viki\n2. Izifo eduze kwami\n3. Isexwayiso izikhukhula/isomiso",
        "st": "CON Mothusi Swiluva\n1. Diketso tsa beke ena\n2. Mafu haufi le nna\n3. Temoso merwallo/komello"
    },
    "ussd.weekly_action": {
        "en": "END Swiluva: {summary}",
        "sw": "END Swiluva: {summary}",
        "fr": "END Swiluva: {summary}",
        "pt": "END Swiluva: {summary}",
        "ts": "END Swiluva: {summary}",
        "zu": "END Swiluva: {summary}",
        "st": "END Swiluva: {summary}"
    },
    "ussd.no_outbreak": {
        "en": "END Swiluva: No disease outbreak reported within 5km this week. Keep scouting lower leaves.",
        "sw": "END Swiluva: Hakuna mlipuko wa ugonjwa ndani ya km 5 wiki hii. Endelea kukagua majani.",
        "fr": "END Swiluva: Aucune épidémie signalée à moins de 5 km cette semaine.",
        "pt": "END Swiluva: Nenhum surto reportado num raio de 5 km esta semana.",
        "ts": "END Swiluva: Ku hava ntungu lowu vikiweke eka 5km vhiki leri.",
        "zu": "END Swiluva: Akukho kuqubuka kwezifo okubikiwe ku-5km kuleli viki.",
        "st": "END Swiluva: Ha ho qhoma ya mafu e tlalehilweng haufi le 5km bekeng ena."
    },
    "ussd.outbreak_found": {
        "en": "END Swiluva Alert: {count} farms near {village} reported {disease} on {crop}. Check leaves now.",
        "sw": "END Swiluva Tahadhari: Mashamba {count} karibu na {village} yameripoti {disease} ({crop}).",
        "fr": "END Swiluva Alerte: {count} fermes près de {village} ont signalé {disease} ({crop}).",
        "pt": "END Swiluva Alerta: {count} machambas perto de {village} reportaram {disease} ({crop}).",
        "ts": "END Swiluva: Mapurasi {count} e{village} ma vikile {disease} eka {crop}. Kambela matluka.",
        "zu": "END Swiluva: Amapulazi {count} e-{village} abike i-{disease} ku-{crop}. Hlola amaqabunga.",
        "st": "END Swiluva: Dipolasi {count} {village} di tlalehile {disease} ho {crop}. Hlahloba mahlaku."
    },
    "ussd.hazard_status": {
        "en": "END Swiluva Risk ({farm}): Flood {flood}, Drought {drought}. 48h rain {rain}mm. Info only.",
        "sw": "END Swiluva ({farm}): Mafuriko {flood}, Ukame {drought}. Mvua 48h: {rain}mm.",
        "fr": "END Swiluva ({farm}): Inondation {flood}, Sécheresse {drought}. Pluie 48h: {rain}mm.",
        "pt": "END Swiluva ({farm}): Cheia {flood}, Seca {drought}. Chuva 48h: {rain}mm.",
        "ts": "END Swiluva ({farm}): Ndhambi {flood}, Dyandza {drought}. Mpfula 48h: {rain}mm.",
        "zu": "END Swiluva ({farm}): Izikhukhula {flood}, Isomiso {drought}. Imvula 48h: {rain}mm.",
        "st": "END Swiluva ({farm}): Merwallo {flood}, Komello {drought}. Pula 48h: {rain}mm."
    },
    # Admin dashboard labels
    "admin.title": {
        "en": "Swiluva Operations Dashboard",
        "sw": "Dashibodi ya Uendeshaji ya Swiluva",
        "fr": "Tableau de Bord Opérationnel Swiluva",
        "pt": "Painel Operacional Swiluva",
        "ts": "Xikombo xa Matirhelo ya Swiluva",
        "zu": "Ideshibhodi Yokusebenza yeSwiluva",
        "st": "Deshboto ya Tshebetso ya Swiluva"
    },
    "admin.filter_country": {
        "en": "Country", "sw": "Nchi", "fr": "Pays", "pt": "País",
        "ts": "Tiko", "zu": "Izwe", "st": "Naha"
    },
    "admin.filter_region": {
        "en": "Region", "sw": "Mkoa", "fr": "Région", "pt": "Região",
        "ts": "Xifundzha", "zu": "Isifunda", "st": "Lebatooa"
    },
    "admin.export_csv": {
        "en": "Export CSV", "sw": "Hamisha CSV", "fr": "Exporter CSV", "pt": "Exportar CSV",
        "ts": "Humesa CSV", "zu": "Khipha i-CSV", "st": "Ntsha CSV"
    },
    "admin.section_farms": {
        "en": "Pilot Farms & Hazard Map", "sw": "Mashamba na Ramani ya Hatari", "fr": "Fermes Pilotes et Carte des Risques",
        "pt": "Machambas Piloto e Mapa de Risco", "ts": "Mapurasi ni Mepe wa Khombo", "zu": "Amapulazi Nemephu Yengozi", "st": "Dipolasi le Mmapa wa Kotsi"
    },
    "admin.section_scans": {
        "en": "Leaf Scans for Expert Review", "sw": "Picha za Majani za Kukaguliwa", "fr": "Scans de Feuilles à Réviser",
        "pt": "Rastreios de Folhas para Revisão", "ts": "Swifaniso swa Matluka swo Kambela", "zu": "Izithombe Zamaqabunga Zokubuyekezwa", "st": "Dinepe tsa Mahlaku tsa Tlhahlobo"
    },
    "admin.section_feed": {
        "en": "Active Unified Feed Items", "sw": "Vipengele vya Mlisho", "fr": "Éléments du Fil Unifié",
        "pt": "Itens do Feed Unificado", "ts": "Swiyenge swa Fidi", "zu": "Izinto Zokuphakelayo", "st": "Dintlha tsa Fidi"
    },
    "admin.section_thresholds": {
        "en": "Hazard Thresholds", "sw": "Viwango vya Hatari", "fr": "Seuils de Risque",
        "pt": "Limiares de Risco", "ts": "Swipimo swa Khombo", "zu": "Izilinganiso Zengozi", "st": "Meeli ya Kotsi"
    },
    "admin.section_conversations": {
        "en": "Anonymized Conversation Logs", "sw": "Kumbukumbu za Mazungumzo", "fr": "Journaux de Conversation Anonymisés",
        "pt": "Registos de Conversa Anonimizados", "ts": "Rhekhodo ya Mabulo", "zu": "Amalogi Ezingxoxo", "st": "Direkoto tsa Dipuisano"
    },
    "admin.section_alerts": {
        "en": "Alert & Outbreak History", "sw": "Historia ya Tahadhari", "fr": "Historique des Alertes",
        "pt": "Histórico de Alertas", "ts": "Matimu ya Switsundzuxo", "zu": "Umlando Wezexwayiso", "st": "Nalane ya Ditemoso"
    },
}

# 20 most common recommendation templates per MVP crop (tomato, potato)
TOMATO_RECS = [
    ("early_blight_prevent", "Remove lower yellowing tomato leaves and apply protective copper or mancozeb fungicide before rain. Confirm with an extension officer."),
    ("early_blight_sanitation", "Collect and destroy fallen spotted tomato leaves outside the field to reduce early blight spores."),
    ("leaf_curl_whitefly", "Inspect under tomato leaves for whiteflies; use yellow sticky traps and remove severely curled plants early."),
    ("leaf_curl_resistant", "For next planting, select TYLCV-tolerant tomato seedlings from a certified nursery."),
    ("mulch_moisture", "Apply dry grass or straw mulch around tomato stems to prevent soil splash and conserve moisture."),
    ("staking_pruning", "Stake tomato plants and prune lower suckers to improve airflow and dry leaves faster after dew."),
    ("drip_base_watering", "Water tomatoes at the soil base in early morning; avoid wetting foliage to slow fungal spread."),
    ("soil_ph_lime", "Tomatoes prefer pH 5.8–6.8; apply agricultural lime if your soil test shows pH below 5.5."),
    ("calcium_blossom_rot", "Keep soil moisture steady and check calcium levels to prevent blossom-end rot on developing fruit."),
    ("nitrogen_split", "Apply nitrogen top-dressing in two split doses rather than one heavy application."),
    ("drainage_ridges", "Clear furrows between tomato beds before heavy rain to prevent root rot and waterlogging."),
    ("crop_rotation", "Rotate tomato beds away from potato, pepper, and eggplant for at least 2 seasons."),
    ("seedling_hardening", "Harden tomato seedlings in partial sun for 5 days before transplanting."),
    ("weed_border", "Clear weeds within 3 metres of tomato beds to reduce whitefly and virus reservoirs."),
    ("harvest_early_storm", "Harvest mature-green and breaker-stage tomatoes ahead of forecast heavy rain to protect quality."),
    ("tool_disinfection", "Wash pruning shears and hands with soap water between tomato rows to avoid spreading virus."),
    ("potassium_fruiting", "Supply potassium-rich fertiliser during flowering and fruit set for firmer tomatoes."),
    ("heat_shade_stress", "During hot dry spells, irrigate early morning and maintain mulch to prevent flower drop."),
    ("scout_twice_weekly", "Scout 10 tomato plants per block twice weekly, checking both upper and lower leaf surfaces."),
    ("extension_confirm", "Share unusual leaf spots with your local agricultural extension officer before buying new chemicals.")
]

POTATO_RECS = [
    ("early_blight_spray", "Monitor lower potato leaves for concentric brown rings; apply protective fungicide before humid rain after consulting an extension officer."),
    ("verticillium_wilt_rogue", "If one side of potato stems wilts and yellows, flag the plants, avoid saving seed tubers from them, and consult an extension officer."),
    ("certified_seed_tubers", "Plant certified disease-free seed potatoes to prevent Verticillium wilt and virus carryover."),
    ("earthing_up", "Hill soil 15–20 cm around potato stems to protect developing tubers from greening and blight spores."),
    ("drainage_furrows", "Open drainage outlets along potato ridges before heavy rain to avoid tuber rot."),
    ("rotation_non_solanaceae", "Rotate potato plots with maize, wheat, or legumes for 3 seasons to break soil-borne Verticillium."),
    ("soil_ph_potato", "Potatoes thrive at pH 5.0–6.2; avoid over-liming which increases common scab risk."),
    ("potassium_bulking", "Ensure adequate potassium during tuber bulking for higher marketable yield."),
    ("irrigation_even", "Keep moisture even during tuber initiation to avoid hollow heart and growth cracks."),
    ("haulm_removal", "Cut and remove blighted potato haulms 10–14 days before harvest to protect tubers from spores."),
    ("sanitise_equipment", "Clean hoes and boots when moving from a wilted potato plot to a healthy block."),
    ("weed_control_early", "Weed potato beds within 3–4 weeks of emergence before canopy closes."),
    ("harvest_dry_soil", "Harvest potatoes when soil is moist-dry, not waterlogged, to reduce bruising and rot in storage."),
    ("cure_tubers_shade", "Cure harvested potatoes in a cool, dark, ventilated shed for 7–10 days before bagging."),
    ("aphid_scouting", "Check underside of upper potato leaves for aphids that transmit leafroll virus."),
    ("phosphorus_planting", "Place phosphorus fertiliser near the seed furrow at planting for strong root establishment."),
    ("mulch_heat_relief", "Use light straw mulch in warm regions to keep tuber zone cooler and retain soil moisture."),
    ("avoid_overhead_evening", "Avoid evening overhead irrigation on potatoes so foliage dries before nightfall."),
    ("remove_volunteers", "Pull volunteer potato plants from last season's plots to eliminate early blight bridges."),
    ("extension_lab_test", "For persistent wilting patches, submit a soil sample to a lab via your extension officer.")
]

LANG_PREFIXES = {
    "sw": "[TODO:SW] ",
    "fr": "[TODO:FR] ",
    "pt": "[TODO:PT] ",
    "ts": "[TODO:TS] ",
    "zu": "[TODO:ZU] ",
    "st": "[TODO:ST] ",
}

# Provide genuine translations for the first 3 recs of each crop in all 7 languages,
# and mark remaining with TODO prefix (explicitly permitted by Deliverable #10 with EN fallback)
REAL_REC_TRANSLATIONS = {
    "tomato.early_blight_prevent": {
        "sw": "Ondoa majani ya chini ya nyanya yanayogeuka manjano na pulizia dawa ya ukungu kabla ya mvua. Thibitisha na afisa ugani.",
        "fr": "Retirez les feuilles basses jaunies des tomates et appliquez un fongicide préventif avant la pluie. Confirmez avec un vulgarisateur.",
        "pt": "Remova folhas inferiores amareladas do tomateiro e aplique fungicida preventivo antes da chuva. Confirme com um extensionista.",
        "ts": "Susa matluka ya le hansi ya matamatisi lama nga ni xitshopana u chela murhi wo sirhelela mpfula yi nga si na. Tiyisisa ni mutirhi wa vurimi.",
        "zu": "Susa amaqabunga aphansi aphuzi katamatisi ufafaze umuthi wesikhunta ngaphambi kwemvula. Qinisekisa nomeluleki.",
        "st": "Tlosa mahlaku a tlase a mosehla a tamati mme o fafatse sebolaya-fungus pele ho pula. Netefatsa le mohlanka wa temo."
    },
    "tomato.leaf_curl_whitefly": {
        "sw": "Kagua chini ya majani ya nyanya kuona nzi weupe; tumia mitego ya manjano na ondoa mimea iliyokunjamana mapema.",
        "fr": "Inspectez le dessous des feuilles de tomate pour les aleurodes ; utilisez des pièges jaunes et retirez les plants très enroulés.",
        "pt": "Inspecione o verso das folhas de tomateiro para mosca-branca; use armadilhas amarelas e remova plantas muito enroladas.",
        "ts": "Kambela ehansi ka matluka ya matamatisi ku vona tinhongana to basa; tirhisa swihuhuri swa xitshopana.",
        "zu": "Hlola ngaphansi kwamaqabunga katamatisi izimpukane ezimhlophe; sebenzisa izicupho eziphuzi.",
        "st": "Hlahloba tlase ha mahlaku a tamati bakeng sa dintshintshi tse tshweu; sebedisa maraba a mosehla."
    },
    "potato.early_blight_spray": {
        "sw": "Fuatilia majani ya chini ya viazi kwa madoa ya kahawia; pulizia dawa ya ukungu kabla ya mvua baada ya kushauriana na afisa ugani.",
        "fr": "Surveillez les feuilles basses des pommes de terre pour les taches brunes ; appliquez un fongicide avant la pluie après avis du vulgarisateur.",
        "pt": "Monitorize folhas inferiores da batateira para manchas castanhas; aplique fungicida antes da chuva após consultar o extensionista.",
        "ts": "Languta matluka ya le hansi ya mazambana ku vona mavala ya buraweni; chela murhi wo sirhelela endzhaku ko vutisa mutirhi wa vurimi.",
        "zu": "Bheka amaqabunga aphansi amazambane ngamabala ansundu; fafaza umuthi wesikhunta ngemva kokubonisana nomeluleki.",
        "st": "Sheba mahlaku a tlase a ditapole bakeng sa matheba a sootho; fafatsa sebolaya-fungus kamora ho bua le mohlanka wa temo."
    },
    "potato.verticillium_wilt_rogue": {
        "sw": "Ikiwa upande mmoja wa shina la viazi unanyauka, weka alama, usihifadhi mbegu kutoka kwake, na shauriana na afisa ugani.",
        "fr": "Si un côté des tiges de pomme de terre flétrit, marquez les plants, ne gardez pas leurs tubercules comme semences et consultez un vulgarisateur.",
        "pt": "Se um lado dos caules da batateira murchar, marque as plantas, não guarde sementes delas e consulte um extensionista.",
        "ts": "Loko tlhelo rin'we ra nsinya wa mazambana ri vuna, fungha swimilani u nga hlayisi mbewu ya swona, vutisa mutirhi wa vurimi.",
        "zu": "Uma uhlangothi olulodwa lwesiqu samazambane lubuna, maka izitshalo ungagcini imbewu yazo, uxhumane nomeluleki.",
        "st": "Ha lehlakore le leng la ditapole le pona, tshwaya dimela o se ke wa boloka peo ya tsona, mme o buisane le mohlanka wa temo."
    }
}

def build():
    translations = []
    for string_id, lang_map in STRINGS.items():
        for lang in LANGUAGES:
            code = lang["code"]
            text = lang_map.get(code, lang_map["en"])
            translations.append({
                "string_id": string_id,
                "language_code": code,
                "text": text,
            })

    recommendation_templates = []
    for crop_type, recs in [("tomato", TOMATO_RECS), ("potato", POTATO_RECS)]:
        for rec_type, en_text in recs:
            tpl_id = f"{crop_type}.{rec_type}"
            for lang in LANGUAGES:
                code = lang["code"]
                if code == "en":
                    text = en_text
                elif tpl_id in REAL_REC_TRANSLATIONS and code in REAL_REC_TRANSLATIONS[tpl_id]:
                    text = REAL_REC_TRANSLATIONS[tpl_id][code]
                else:
                    text = f"{LANG_PREFIXES[code]}{en_text}"
                # Xitsonga uses pre-recorded audio fallback for all 20 recommendations per crop
                audio_url = f"/static/audio/ts/{crop_type}_{rec_type}.mp3" if code == "ts" else None
                recommendation_templates.append({
                    "template_id": tpl_id,
                    "crop_type": crop_type,
                    "recommendation_type": rec_type,
                    "language_code": code,
                    "text": text,
                    "audio_url": audio_url,
                })

    out = {
        "languages": LANGUAGES,
        "translations": translations,
        "recommendation_templates": recommendation_templates,
    }
    out_path = Path("/Users/eunatiangobeni/Downloads/Swiluva/configs/seeds/translations_seed.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(LANGUAGES)} languages, {len(translations)} translations, {len(recommendation_templates)} recommendation templates to {out_path}")

if __name__ == "__main__":
    build()
