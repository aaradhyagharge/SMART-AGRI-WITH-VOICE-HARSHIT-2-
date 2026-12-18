(function () {

    const widget = document.createElement("div");

    widget.innerHTML = `
        <div id="sfVoicePanel" hidden
            style="
                position:fixed;
                top:90px;
                right:20px;
                width:min(350px, calc(100vw - 40px));
                background:white;
                color:#183d29;
                padding:20px;
                border:1px solid #ddd;
                border-radius:16px;
                box-shadow:0 10px 40px #0003;
                z-index:99999;
                box-sizing:border-box;
            ">

            <div style="display:flex;justify-content:space-between;align-items:center;">
                <h3>🌱 SmartFarm Assistant</h3>
                <button type="button"
                    onclick="openVoiceAssistant()">✕</button>
            </div>

            <p>Ask me about your farm.</p>

            <select id="sfVoiceLanguage"
                style="width:100%;padding:10px;margin:10px 0;">
                <option value="en-IN">English</option>
                <option value="hi-IN">हिन्दी</option>
                <option value="mr-IN">मराठी</option>
            </select>

            <div id="sfVoiceResponse"
                style="
                    background:#edf7ee;
                    padding:15px;
                    border-radius:10px;
                    margin:10px 0;
                    line-height:1.6;
                ">
                Hello! How can I help you today?
            </div>

            <button id="sfSpeakButton"
                class="primary-btn"
                type="button"
                style="width:100%;">
                🎤 Start Speaking
            </button>

            <form id="sfVoiceForm">

                <input id="sfVoiceInput"
                    placeholder="Or type your command..."
                    style="
                        width:100%;
                        padding:10px;
                        margin:12px 0;
                        box-sizing:border-box;
                    "
                    required>

                <button type="submit"
                    class="primary-btn"
                    style="width:100%;">
                    Ask Assistant
                </button>

            </form>

        </div>
    `;

    document.body.appendChild(widget);

    const panel = document.getElementById("sfVoicePanel");
    const response = document.getElementById("sfVoiceResponse");
    const language = document.getElementById("sfVoiceLanguage");
    const input = document.getElementById("sfVoiceInput");
    const mic = document.getElementById("sfSpeakButton");

    // Open and close assistant

    window.openVoiceAssistant = function () {

        panel.hidden = !panel.hidden;

    };

    // Multilingual responses

    function translate(en, hi, mr) {

        if (language.value === "hi-IN") return hi;

        if (language.value === "mr-IN") return mr;

        return en;

    }

    // Speak the assistant response

    function speak(message) {

        response.textContent = message;

        if (!window.speechSynthesis) return;

        window.speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(message);

        speech.lang = language.value;
        speech.rate = 0.95;

        window.speechSynthesis.speak(speech);

    }

    // Read current dashboard values

    function getValue(id) {

        return document.getElementById(id)?.textContent.trim()
            || "--";

    }

    // Navigate to dashboard section

    function navigate(id) {

        const section = document.getElementById(id);

        if (!section) return false;

        section.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

        return true;

    }

    // Understand commands

    function processCommand(text) {

        const command = text.toLowerCase().trim();

        input.value = text;

        const matches = words =>
            words.some(word => command.includes(word));

        // Read dashboard values

        const fields = getValue("totalFields");
        const healthy = getValue("healthyFields");
        const alerts = getValue("activeAlerts");
        const irrigation = getValue("irrigationFields");

        const moisture = getValue("avgMoisture");
        const temperature = getValue("avgTemperature");
        const humidity = getValue("avgHumidity");
        const rainfall = getValue("totalRainfall");

        // ALERTS

        if (matches([
            "alert", "warning", "danger",
            "चेतावनी", "अलर्ट", "धोका", "इशारा"
        ])) {

            navigate("alerts");

            speak(translate(
                `There are ${alerts} active environmental alerts. Please review the alerts section.`,
                `${alerts} सक्रिय पर्यावरण चेतावनियाँ हैं।`,
                `${alerts} सक्रिय पर्यावरण सूचना आहेत.`
            ));

        }

        // PREDICTIONS

        else if (matches([
            "predict", "forecast", "future",
            "tomorrow", "पूर्वानुमान", "भविष्य", "अंदाज"
        ])) {

            if (navigate("predictions")) {

                speak(translate(
                    "Opening irrigation predictions. Select a field to check its future water requirements.",
                    "भविष्य की सिंचाई आवश्यकता जानने के लिए खेत चुनें।",
                    "भविष्यातील सिंचनाची गरज जाणून घेण्यासाठी शेत निवडा."
                ));

            } else {

                navigate("irrigation");

                speak(translate(
                    "A separate prediction section is unavailable. Opening irrigation management.",
                    "पूर्वानुमान अनुभाग उपलब्ध नहीं है। सिंचाई प्रबंधन खोल रहे हैं।",
                    "अंदाज विभाग उपलब्ध नाही. सिंचन व्यवस्थापन उघडत आहे."
                ));

            }

        }

        // ANALYTICS

        else if (matches([
            "analytics", "history", "historical",
            "graph", "chart", "विश्लेषण", "इतिहास"
        ])) {

            navigate("analytics");

            speak(translate(
                `Opening historical analytics for your ${fields} fields. You can compare environmental readings here.`,
                `आपके ${fields} खेतों का ऐतिहासिक विश्लेषण खोल रहे हैं।`,
                `तुमच्या ${fields} शेतांचे ऐतिहासिक विश्लेषण उघडत आहे.`
            ));

        }

        // IRRIGATION

        else if (matches([
            "irrigation", "water", "watering",
            "सिंचाई", "पानी", "पाणी", "सिंचन"
        ])) {

            navigate("irrigation");

            speak(translate(
                `${irrigation} fields currently require irrigation. Select a field to calculate its water requirement.`,
                `${irrigation} खेतों को सिंचाई की आवश्यकता है।`,
                `${irrigation} शेतांना सिंचनाची आवश्यकता आहे.`
            ));

        }

        // SOIL MOISTURE

        else if (matches([
            "moisture", "soil", "नमी", "मिट्टी", "ओलावा", "माती"
        ])) {

            navigate("sensors");

            speak(translate(
                `Current average soil moisture is ${moisture}.`,
                `मिट्टी की औसत नमी ${moisture} है।`,
                `मातीतील सरासरी ओलावा ${moisture} आहे.`
            ));

        }

        // TEMPERATURE

        else if (matches(["temperature", "तापमान"])) {

            navigate("sensors");

            speak(translate(
                `Average temperature is ${temperature}.`,
                `औसत तापमान ${temperature} है।`,
                `सरासरी तापमान ${temperature} आहे.`
            ));

        }

        // HUMIDITY

        else if (matches(["humidity", "आर्द्रता"])) {

            navigate("sensors");

            speak(translate(
                `Average humidity is ${humidity}.`,
                `औसत आर्द्रता ${humidity} है।`,
                `सरासरी आर्द्रता ${humidity} आहे.`
            ));

        }

        // RAINFALL

        else if (matches([
            "rain", "rainfall", "बारिश", "वर्षा", "पाऊस"
        ])) {

            navigate("sensors");

            speak(translate(
                `The dashboard rainfall reading is ${rainfall}.`,
                `वर्षा की रीडिंग ${rainfall} है।`,
                `पावसाची नोंद ${rainfall} आहे.`
            ));

        }

        // ALL SENSORS

        else if (matches(["sensor", "सेंसर", "सेन्सर"])) {

            navigate("sensors");

            speak(translate(
                `Soil moisture is ${moisture}, temperature is ${temperature}, humidity is ${humidity}, and rainfall is ${rainfall}.`,
                `नमी ${moisture}, तापमान ${temperature}, आर्द्रता ${humidity} और वर्षा ${rainfall} है।`,
                `ओलावा ${moisture}, तापमान ${temperature}, आर्द्रता ${humidity} आणि पाऊस ${rainfall} आहे.`
            ));

        }

        // FIELDS

        else if (matches([
            "field", "crop", "खेत", "फसल", "शेत", "पीक"
        ])) {

            navigate("fields");

            speak(translate(
                `You are monitoring ${fields} fields. ${healthy} fields are currently healthy.`,
                `आप ${fields} खेतों की निगरानी कर रहे हैं। ${healthy} खेत स्वस्थ हैं।`,
                `तुम्ही ${fields} शेतांचे निरीक्षण करत आहात. ${healthy} शेते निरोगी आहेत.`
            ));

        }

        // DASHBOARD

        else if (matches([
            "dashboard", "home", "overview",
            "डैशबोर्ड", "डॅशबोर्ड"
        ])) {

            navigate("dashboard");

            speak(translate(
                `You have ${fields} fields, ${healthy} healthy fields, ${irrigation} fields requiring irrigation and ${alerts} active alerts.`,
                `कुल ${fields} खेत हैं। ${healthy} स्वस्थ हैं। ${irrigation} खेतों को सिंचाई चाहिए। ${alerts} चेतावनियाँ हैं।`,
                `एकूण ${fields} शेते आहेत. ${healthy} निरोगी आहेत. ${irrigation} शेतांना सिंचन आवश्यक आहे. ${alerts} सूचना आहेत.`
            ));

        }

        else {

            speak(translate(
                "Please ask me about irrigation, fields, sensors, analytics or alerts.",
                "कृपया सिंचाई, खेत, सेंसर या चेतावनी के बारे में पूछें।",
                "कृपया सिंचन, शेत, सेन्सर किंवा सूचनांबद्दल विचारा."
            ));

        }

    }

    // Start voice recognition

    mic.addEventListener("click", function () {

        const SpeechRecognition =
            window.SpeechRecognition ||
            window.webkitSpeechRecognition;

        if (!SpeechRecognition) {

            response.textContent =
                "Voice recognition is unavailable. Please type your command.";

            return;

        }

        if (window.speechSynthesis) {
            window.speechSynthesis.cancel();
        }

        const recognition = new SpeechRecognition();

        recognition.lang = language.value;
        recognition.continuous = false;
        recognition.interimResults = false;

        recognition.onstart = function () {

            mic.disabled = true;

            mic.textContent = "🎤 Listening...";

            response.textContent = translate(
                "Listening...",
                "सुन रहे हैं...",
                "ऐकत आहे..."
            );

        };

        recognition.onresult = function (event) {

            const transcript =
                event.results[0][0].transcript;

            processCommand(transcript);

        };

        recognition.onerror = function (event) {

            response.textContent =
                "Microphone error: " + event.error;

        };

        recognition.onend = function () {

            mic.disabled = false;

            mic.textContent = "🎤 Start Speaking";

        };

        try {

            recognition.start();

        } catch (error) {

            response.textContent = error.message;

        }

    });

    // Typed commands

    document.getElementById("sfVoiceForm")
        .addEventListener("submit", function (event) {

            event.preventDefault();

            processCommand(input.value);

        });

    console.log("SmartFarm Voice Assistant loaded successfully.");

})();
