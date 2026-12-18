(function () {

    const translations = `

Dashboard|डैशबोर्ड|डॅशबोर्ड
▦ Dashboard|▦ डैशबोर्ड|▦ डॅशबोर्ड
▣ Farm & Fields|▣ खेत और फसलें|▣ शेत आणि पिके
◉ Virtual Sensors|◉ वर्चुअल सेंसर|◉ आभासी सेन्सर
💧 Smart Irrigation|💧 स्मार्ट सिंचाई|💧 स्मार्ट सिंचन
▥ Analytics|▥ विश्लेषण|▥ विश्लेषण
♧ Alerts|♧ चेतावनियाँ|♧ सूचना
MAIN MENU|मुख्य मेनू|मुख्य मेनू
Virtual IoT System|वर्चुअल IoT सिस्टम|आभासी IoT प्रणाली
Simulation Active|सिमुलेशन सक्रिय|सिम्युलेशन सक्रिय
LIVE SIMULATION|लाइव सिमुलेशन|थेट सिम्युलेशन
Farm Monitoring Dashboard|कृषि निगरानी डैशबोर्ड|शेती निरीक्षण डॅशबोर्ड
Monitor your agricultural fields in one place.|अपने सभी खेतों की एक जगह निगरानी करें।|तुमच्या सर्व शेतांचे एकाच ठिकाणी निरीक्षण करा.
Welcome to SmartFarm 🌿|स्मार्टफार्म में आपका स्वागत है 🌿|स्मार्टफार्ममध्ये आपले स्वागत आहे 🌿
Your centralized virtual farm monitoring platform.|आपका केंद्रीकृत कृषि निगरानी प्लेटफॉर्म।|तुमचे केंद्रीकृत शेती निरीक्षण व्यासपीठ.
↻ Refresh Sensors|↻ सेंसर अपडेट करें|↻ सेन्सर अपडेट करा
Total Fields|कुल खेत|एकूण शेते
Healthy Fields|स्वस्थ खेत|निरोगी शेते
Irrigation Required|सिंचाई आवश्यक|सिंचन आवश्यक
Irrigation Not Required|सिंचाई आवश्यक नहीं|सिंचन आवश्यक नाही
Active Alerts|सक्रिय चेतावनियाँ|सक्रिय सूचना
Registered agricultural fields|पंजीकृत कृषि क्षेत्र|नोंदणीकृत कृषी क्षेत्रे
Currently within monitored limits|वर्तमान में निर्धारित सीमा के भीतर|सध्या निर्धारित मर्यादेत
Fields below moisture threshold|कम नमी वाले खेत|कमी ओलावा असलेली शेते
Unfavorable conditions detected|प्रतिकूल परिस्थितियाँ पाई गईं|प्रतिकूल परिस्थिती आढळली
Field Monitoring|खेत की निगरानी|शेत निरीक्षण
Environmental conditions across your fields|आपके खेतों की पर्यावरणीय स्थिति|तुमच्या शेतांची पर्यावरणीय स्थिती
+ Add New Field|+ नया खेत जोड़ें|+ नवीन शेत जोडा
Environmental Overview|पर्यावरण का अवलोकन|पर्यावरणाचा आढावा
Sensor readings across all agricultural fields|सभी खेतों के सेंसर रिकॉर्ड|सर्व शेतांच्या सेन्सर नोंदी
Soil Moisture|मिट्टी की नमी|मातीतील ओलावा
Temperature|तापमान|तापमान
Humidity|आर्द्रता|आर्द्रता
Rainfall|वर्षा|पाऊस
Soil pH|मिट्टी का पीएच|मातीचा पीएच
Wind Speed|हवा की गति|वाऱ्याचा वेग
Light Intensity|प्रकाश की तीव्रता|प्रकाशाची तीव्रता
Average across fields|सभी खेतों का औसत|सर्व शेतांची सरासरी
Latest simulated readings|नवीनतम सिमुलेटेड रिकॉर्ड|नवीनतम सिम्युलेटेड नोंदी
Smart Irrigation Management|स्मार्ट सिंचाई प्रबंधन|स्मार्ट सिंचन व्यवस्थापन
Calculate field-wise water requirements|प्रत्येक खेत की पानी की आवश्यकता की गणना करें|प्रत्येक शेताची पाण्याची गरज मोजा
Select Agricultural Field|कृषि क्षेत्र चुनें|कृषी क्षेत्र निवडा
Select field|खेत चुनें|शेत निवडा
Analyze Irrigation|सिंचाई का विश्लेषण करें|सिंचनाचे विश्लेषण करा
Select a field to calculate its irrigation requirement.|सिंचाई की आवश्यकता जानने के लिए खेत चुनें।|सिंचनाची गरज मोजण्यासाठी शेत निवडा.
Water Requirement|पानी की आवश्यकता|पाण्याची गरज
Estimated Water Requirement|अनुमानित पानी की आवश्यकता|अंदाजित पाण्याची गरज
Current Soil Moisture|वर्तमान मिट्टी की नमी|सध्याचा मातीतील ओलावा
Moisture Threshold|नमी की सीमा|ओलाव्याची मर्यादा
Target Moisture|लक्षित नमी|लक्ष्यित ओलावा
Effective Rainfall|प्रभावी वर्षा|प्रभावी पाऊस
Calculating water requirements...|पानी की आवश्यकता की गणना हो रही है...|पाण्याची गरज मोजली जात आहे...
Environmental Analytics|पर्यावरणीय विश्लेषण|पर्यावरणीय विश्लेषण
Historical trends for all monitored environmental parameters|सभी पर्यावरणीय मापदंडों के ऐतिहासिक रुझान|सर्व पर्यावरणीय घटकांचे ऐतिहासिक कल
Analysis Mode|विश्लेषण मोड|विश्लेषण प्रकार
Selected Field|चयनित खेत|निवडलेले शेत
Compare All Fields|सभी खेतों की तुलना करें|सर्व शेतांची तुलना करा
Agricultural Field|कृषि क्षेत्र|कृषी क्षेत्र
Number of Readings|रीडिंग की संख्या|नोंदींची संख्या
Last 30 readings|पिछली 30 रीडिंग|मागील 30 नोंदी
Last 100 readings|पिछली 100 रीडिंग|मागील 100 नोंदी
Last 500 readings|पिछली 500 रीडिंग|मागील 500 नोंदी
↻ Refresh Analytics|↻ विश्लेषण अपडेट करें|↻ विश्लेषण अपडेट करा
Select a field or compare all fields to view historical readings.|पुराने रिकॉर्ड देखने के लिए खेत चुनें या सभी खेतों की तुलना करें।|जुन्या नोंदी पाहण्यासाठी शेत निवडा किंवा सर्व शेतांची तुलना करा.
Percentage (%)|प्रतिशत (%)|टक्केवारी (%)
Degrees Celsius (°C)|डिग्री सेल्सियस (°C)|अंश सेल्सिअस (°C)
Millimetres (mm)|मिलीमीटर (mm)|मिलीमीटर (mm)
Environmental Alerts|पर्यावरणीय चेतावनियाँ|पर्यावरणीय सूचना
Real-time crop-specific environmental anomaly detection|फसल के अनुसार पर्यावरणीय असामान्यताओं की पहचान|पिकानुसार पर्यावरणीय असामान्यता शोध
↻ Refresh Alerts|↻ चेतावनियाँ अपडेट करें|↻ सूचना अपडेट करा
Normal Fields|सामान्य खेत|सामान्य शेते
Warning Fields|चेतावनी वाले खेत|इशारा असलेली शेते
Critical Fields|गंभीर स्थिति वाले खेत|गंभीर स्थितीतील शेते
Within environmental thresholds|पर्यावरणीय सीमा के भीतर|पर्यावरणीय मर्यादेत
Conditions requiring attention|ध्यान देने योग्य स्थितियाँ|लक्ष देण्याची गरज असलेली स्थिती
Severe environmental anomalies|गंभीर पर्यावरणीय असामान्यताएँ|गंभीर पर्यावरणीय असामान्यता
Active Environmental Anomalies|सक्रिय पर्यावरणीय असामान्यताएँ|सक्रिय पर्यावरणीय असामान्यता
Crop-Specific Environmental Thresholds|फसल आधारित पर्यावरणीय सीमाएँ|पिकानुसार पर्यावरणीय मर्यादा
Configured monitoring ranges for each agricultural field|प्रत्येक खेत के लिए निर्धारित निगरानी सीमाएँ|प्रत्येक शेतासाठी निर्धारित निरीक्षण मर्यादा
Historical Alert Statistics|पुरानी चेतावनियों के आँकड़े|जुन्या सूचनांची आकडेवारी
Previously recorded environmental alert events|पहले दर्ज की गई पर्यावरणीय चेतावनियाँ|पूर्वी नोंदवलेल्या पर्यावरणीय सूचना
Total Recorded Alerts|कुल दर्ज चेतावनियाँ|एकूण नोंदवलेल्या सूचना
Recorded Warnings|दर्ज चेतावनियाँ|नोंदवलेले इशारे
Recorded Critical Alerts|दर्ज गंभीर चेतावनियाँ|नोंदवलेल्या गंभीर सूचना
All stored alert events|सभी संग्रहीत चेतावनियाँ|सर्व संग्रहित सूचना
Historical warning events|पुरानी चेतावनी घटनाएँ|जुन्या इशाऱ्यांच्या नोंदी
Historical critical events|पुरानी गंभीर घटनाएँ|जुन्या गंभीर घटनांच्या नोंदी
Field-wise Alert Statistics|खेत अनुसार चेतावनी आँकड़े|शेतनिहाय सूचनांची आकडेवारी
Parameter-wise Alert Statistics|मापदंड अनुसार चेतावनी आँकड़े|घटकनिहाय सूचनांची आकडेवारी
Historical Alert Records|पुरानी चेतावनी के रिकॉर्ड|जुन्या सूचनांच्या नोंदी
Filter previously detected environmental anomalies|पुरानी पर्यावरणीय असामान्यताएँ फ़िल्टर करें|जुन्या पर्यावरणीय असामान्यता फिल्टर करा
Recorded Alerts|दर्ज चेतावनियाँ|नोंदवलेल्या सूचना
All Fields|सभी खेत|सर्व शेते
All Severities|सभी गंभीरता स्तर|सर्व तीव्रता पातळ्या
All Parameters|सभी मापदंड|सर्व घटक
Record Limit|रिकॉर्ड की सीमा|नोंदींची मर्यादा
Last 50 Alerts|पिछली 50 चेतावनियाँ|मागील 50 सूचना
Last 100 Alerts|पिछली 100 चेतावनियाँ|मागील 100 सूचना
Last 500 Alerts|पिछली 500 चेतावनियाँ|मागील 500 सूचना
↻ Refresh History|↻ इतिहास अपडेट करें|↻ इतिहास अपडेट करा
Date & Time|दिनांक और समय|दिनांक आणि वेळ
Field|खेत|शेत
Crop|फसल|पीक
Parameter|मापदंड|घटक
Status|स्थिति|स्थिती
Severity|गंभीरता|तीव्रता
Condition|स्थिति|स्थिती
Recorded Value|दर्ज मूल्य|नोंदवलेले मूल्य
Threshold|सीमा|मर्यादा
Recommendation|सुझाव|शिफारस
Recommendation:|सुझाव:|शिफारस:
Analysis:|विश्लेषण:|विश्लेषण:
Environmental Parameter|पर्यावरणीय मापदंड|पर्यावरणीय घटक
Current Reading|वर्तमान रीडिंग|सध्याची नोंद
Healthy|स्वस्थ|निरोगी
Normal|सामान्य|सामान्य
Warning|चेतावनी|इशारा
Critical|गंभीर|गंभीर
Required|आवश्यक|आवश्यक
Not Required|आवश्यक नहीं|आवश्यक नाही
💧 Irrigation: Required|💧 सिंचाई आवश्यक|💧 सिंचन आवश्यक
💧 Irrigation: Not Required|💧 सिंचाई आवश्यक नहीं|💧 सिंचन आवश्यक नाही
Delete Field|खेत हटाएँ|शेत हटवा
Add Agricultural Field|कृषि क्षेत्र जोड़ें|कृषी क्षेत्र जोडा
Field Name|खेत का नाम|शेताचे नाव
Crop Type|फसल का प्रकार|पिकाचा प्रकार
Field Area (Acres)|क्षेत्रफल (एकड़)|क्षेत्रफळ (एकर)
Soil Type|मिट्टी का प्रकार|मातीचा प्रकार
Create Field|खेत बनाएँ|शेत तयार करा
Wheat|गेहूँ|गहू
Rice|धान|भात
Tomato|टमाटर|टोमॅटो
Cotton|कपास|कापूस
Sugarcane|गन्ना|ऊस
Maize|मक्का|मका
Loamy|दोमट मिट्टी|चिकणमिश्रित माती
Clay|चिकनी मिट्टी|चिकणमाती
Sandy|रेतीली मिट्टी|वालुकामय माती
Black Soil|काली मिट्टी|काळी माती
Red Soil|लाल मिट्टी|लाल माती
Loading fields...|खेत लोड हो रहे हैं...|शेते लोड होत आहेत...
Loading current conditions...|वर्तमान स्थिति लोड हो रही है...|सध्याची स्थिती लोड होत आहे...
Loading environmental alerts...|पर्यावरणीय चेतावनियाँ लोड हो रही हैं...|पर्यावरणीय सूचना लोड होत आहेत...
Loading thresholds...|सीमाएँ लोड हो रही हैं...|मर्यादा लोड होत आहेत...
Loading historical alerts...|पुरानी चेतावनियाँ लोड हो रही हैं...|जुन्या सूचना लोड होत आहेत...
Loading records...|रिकॉर्ड लोड हो रहे हैं...|नोंदी लोड होत आहेत...
No fields added yet.|अभी कोई खेत नहीं जोड़ा गया है।|अद्याप कोणतेही शेत जोडलेले नाही.
No recorded alerts.|कोई दर्ज चेतावनी नहीं।|कोणतीही नोंदवलेली सूचना नाही.
✓ No unfavorable conditions detected|✓ कोई प्रतिकूल परिस्थिति नहीं मिली|✓ कोणतीही प्रतिकूल परिस्थिती आढळली नाही
Irrigation Prediction|सिंचाई पूर्वानुमान|सिंचन अंदाज
Predict Irrigation|सिंचाई का पूर्वानुमान|सिंचनाचा अंदाज
Crop Recommendations|फसल संबंधी सुझाव|पिकांसाठी शिफारसी
Ask Assistant|सहायक से पूछें|सहाय्यकाला विचारा
Ask me about your farm.|अपने खेत के बारे में पूछें।|तुमच्या शेताबद्दल विचारा.
🎤 Start Speaking|🎤 बोलना शुरू करें|🎤 बोलायला सुरुवात करा
🎤 Listening...|🎤 सुन रहे हैं...|🎤 ऐकत आहे...
Hello! How can I help you today?|नमस्ते! मैं आपकी क्या मदद कर सकता हूँ?|नमस्कार! मी तुम्हाला कशी मदत करू शकतो?
Or type your command...|या अपना सवाल लिखें...|किंवा तुमचा प्रश्न लिहा...
Example: West Field|उदाहरण: पश्चिम खेत|उदाहरण: पश्चिम शेत
Example: 2.5|उदाहरण: 2.5|उदाहरण: 2.5
Smart Agriculture System|स्मार्ट कृषि प्रणाली|स्मार्ट शेती प्रणाली
SmartFarm Virtual IoT Monitoring System · All sensor readings are simulated.|स्मार्टफार्म निगरानी प्रणाली · सभी सेंसर रीडिंग सिमुलेटेड हैं।|स्मार्टफार्म निरीक्षण प्रणाली · सर्व सेन्सर नोंदी सिम्युलेटेड आहेत.

    `;

    // Build the translation dictionary.

    const dictionary = {};

    function normalize(text) {
        return text.trim().replace(/\s+/g, " ").toLowerCase();
    }

    translations.trim().split("\n").forEach(line => {

        const parts = line.trim().split("|");

        if (parts.length === 3) {

            dictionary[normalize(parts[0])] = {
                en: parts[0],
                hi: parts[1],
                mr: parts[2]
            };

        }

    });

    const languageSelect =
        document.getElementById("languageSelect");

    if (!languageSelect) {

        console.error("Language dropdown not found.");
        return;

    }

    let currentLanguage = "en";

    try {
        currentLanguage =
            localStorage.getItem("smartfarm_language") || "en";
    } catch (error) {}

    if (!["en", "hi", "mr"].includes(currentLanguage)) {
        currentLanguage = "en";
    }

    const originals = new WeakMap();

    // Translate text while preserving the HTML structure.

    function translatePage() {

        observer.disconnect();

        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_TEXT
        );

        let node;

        while ((node = walker.nextNode())) {

            const parent = node.parentElement;

            if (!parent || parent.closest(
                "script, style, canvas, textarea, " +
                "#languageSelect, #sfVoiceLanguage, " +
                "#sfVoiceResponse, .field-header h3"
            )) {
                continue;
            }

            const existingText = node.nodeValue;

            let record = originals.get(node);

            // Handle content refreshed by app.js.

            if (!record || existingText !== record.applied) {

                record = {
                    original: existingText,
                    applied: existingText
                };

                originals.set(node, record);

            }

            const match =
                dictionary[normalize(record.original)];

            // Leave unrecognized text unchanged.

            if (!match) continue;

            // Preserve backend option values.

            if (parent.tagName === "OPTION" &&
                !parent.hasAttribute("value")) {

                parent.setAttribute("value", parent.value);

            }

            const translated = currentLanguage === "en"
                ? record.original
                : match[currentLanguage];

            if (node.nodeValue !== translated) {
                node.nodeValue = translated;
            }

            record.applied = translated;

        }

        // Translate input placeholders.

        document.querySelectorAll("input[placeholder]")
            .forEach(element => {

                if (!element.dataset.originalPlaceholder) {

                    element.dataset.originalPlaceholder =
                        element.placeholder;

                }

                const original =
                    element.dataset.originalPlaceholder;

                const match = dictionary[normalize(original)];

                if (match) {

                    element.placeholder =
                        currentLanguage === "en"
                            ? original
                            : match[currentLanguage];

                }

            });

        document.documentElement.lang = currentLanguage;

        observer.observe(document.body, {
            childList: true,
            subtree: true,
            characterData: true
        });

    }

    // Automatically translate refreshed sensor cards,
    // irrigation results and alert labels.

    let pending = false;

    const observer = new MutationObserver(() => {

        if (pending) return;

        pending = true;

        requestAnimationFrame(() => {

            pending = false;
            translatePage();

        });

    });

    // Change the selected language.

    function changeLanguage(value) {

        if (!["en", "hi", "mr"].includes(value)) return;

        currentLanguage = value;
        languageSelect.value = value;

        try {

            localStorage.setItem(
                "smartfarm_language",
                currentLanguage
            );

        } catch (error) {}

        // Synchronize the voice assistant language.

        const voiceLanguage =
            document.getElementById("sfVoiceLanguage");

        if (voiceLanguage) {

            voiceLanguage.value = {
                en: "en-IN",
                hi: "hi-IN",
                mr: "mr-IN"
            }[currentLanguage];

            const voiceResponse =
                document.getElementById("sfVoiceResponse");

            if (voiceResponse) {

                voiceResponse.textContent = {
                    en: "Hello! How can I help you today?",
                    hi: "नमस्ते! मैं आपकी क्या मदद कर सकता हूँ?",
                    mr: "नमस्कार! मी तुम्हाला कशी मदत करू शकतो?"
                }[currentLanguage];

            }

        }

        translatePage();

    }

    // Dashboard dropdown.

    languageSelect.addEventListener("change", function () {

        changeLanguage(this.value);

    });

    // Voice assistant dropdown.

    const voiceLanguage =
        document.getElementById("sfVoiceLanguage");

    if (voiceLanguage) {

        voiceLanguage.addEventListener("change", function () {

            changeLanguage(this.value.split("-")[0]);

        });

    }

    // Apply saved language when the page loads.

    changeLanguage(currentLanguage);

    console.log("SmartFarm language system loaded.");

})();
