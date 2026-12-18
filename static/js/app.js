let historyCharts = {};
let currentFields = [];
let historyRequestId = 0;
let alertHistoryRequestId = 0;
let advancedAlertRequestId = 0;
let dashboardRequestId = 0;
let simulationRunning = false;

const HISTORY_PARAMETERS = [
    {
        key: "moisture",
        canvas: "moistureChart",
        label: "Soil Moisture (%)",
        color: "#198754",
        fill: "rgba(25,135,84,0.10)",
        min: 0,
        max: 100
    },
    {
        key: "temperature",
        canvas: "temperatureChart",
        label: "Temperature (°C)",
        color: "#e67e22",
        fill: "rgba(230,126,34,0.10)"
    },
    {
        key: "humidity",
        canvas: "humidityChart",
        label: "Humidity (%)",
        color: "#2878c8",
        fill: "rgba(40,120,200,0.10)",
        min: 0,
        max: 100
    },
    {
        key: "rainfall",
        canvas: "rainfallChart",
        label: "Rainfall (mm)",
        color: "#16a6b6",
        fill: "rgba(22,166,182,0.10)",
        min: 0
    }
];


// ==========================================
// API HELPER
// ==========================================

const login = document.getElementById("signin");
const loginForm = document.getElementById("loginForm");
let authorization = "";

async function api(url, options = {}) {
    const response = await fetch(window.apiOrigin + url, {
        ...options,
        headers: {
            Authorization: authorization,
            ...(options.body ? {"Content-Type": "application/json"} : {})
        },
        credentials: "omit",
        redirect: "error"
    });
    if (response.status === 401) {
        authorization = "";
        if (!login.open) login.showModal();
        throw new Error("Invalid username or password.");
    }
    if (response.status === 204) return;
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
}

// ==========================================
// HTML ESCAPING
// ==========================================

function escapeHTML(value) {

    return String(value ?? "").replace(
        /[&<>"']/g,
        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]
    );
}


// ==========================================
// GENERAL HELPERS
// ==========================================

function average(fields, key) {

    if (!fields.length) return 0;

    return fields.reduce(
        (sum, field) => sum + Number(field[key]),
        0
    ) / fields.length;
}

function setText(id, value) {

    const element = document.getElementById(id);

    if (element) {
        element.textContent = value;
    }
}

function statusClass(status) {

    if (status === "Critical") return "critical";
    if (status === "Warning") return "warning";

    return "healthy";
}

function parameterUnit(parameter) {

    if (parameter === "Temperature") return "°C";
    if (parameter === "Rainfall") return " mm";

    if (
        parameter === "Soil Moisture" ||
        parameter === "Humidity"
    ) {
        return "%";
    }

    return "";
}

function formatAlertValue(value, parameter) {

    if (
        value === null ||
        value === undefined ||
        !Number.isFinite(Number(value))
    ) {
        return "--";
    }

    return Number(value).toFixed(1) +
        parameterUnit(parameter);
}

function formatThresholdRange(range, unit) {

    if (!Array.isArray(range) || range.length < 2) {
        return "--";
    }

    return `${range[0]}–${range[1]}${unit}`;
}

function formatAlertTimestamp(timestamp) {

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return timestamp;
    }

    return date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit"
    });
}


// ==========================================
// LOAD DASHBOARD
// ==========================================

async function loadDashboard() {

    const requestId = ++dashboardRequestId;

    try {

        const data = await api("/api/dashboard");

        if (requestId !== dashboardRequestId) return;

        currentFields = data.fields;

        setText("totalFields", data.summary.total_fields);

        setText(
            "healthyFields",
            data.summary.healthy_fields
        );

        setText(
            "irrigationFields",
            data.summary.irrigation_required
        );

        setText("activeAlerts", data.summary.alerts);

        setText(
            "avgMoisture",
            average(currentFields, "moisture").toFixed(1) + "%"
        );

        setText(
            "avgTemperature",
            average(currentFields, "temperature").toFixed(1) + "°C"
        );

        setText(
            "avgHumidity",
            average(currentFields, "humidity").toFixed(1) + "%"
        );

        const totalRainfall = currentFields.reduce(
            (sum, field) => sum + Number(field.rainfall),
            0
        );

        setText(
            "totalRainfall",
            totalRainfall.toFixed(1) + " mm"
        );

        renderFields(currentFields);

        updateFieldSelector(currentFields);

        updateIrrigationSelector(currentFields);

        await loadAdvancedAlerts(data.anomalies);

    } catch (error) {

        console.error(error);
        if (login.open) throw error;
        alert(error.message);
    }
}


// ==========================================
// FIELD MONITORING
// ==========================================

function renderFields(fields) {

    const container =
        document.getElementById("fieldsGrid");

    if (!fields.length) {

        container.textContent = "No fields added yet.";
        return;
    }

    container.innerHTML = fields.map(field => `

        <div class="field-card">

            <div class="field-header">

                <div>
                    <h3>${escapeHTML(field.name)}</h3>

                    <p>
                        ${escapeHTML(field.crop)} ·
                        ${Number(field.area)} acres
                    </p>
                </div>

                <span
                    id="fieldStatus-${Number(field.id)}"
                    class="status ${statusClass(field.status)}"
                >
                    ${escapeHTML(field.status)}
                </span>

            </div>

            <div class="field-metrics">

                <div class="metric">
                    <small>Soil Moisture</small>
                    <strong>${Number(field.moisture)}%</strong>
                </div>

                <div class="metric">
                    <small>Temperature</small>
                    <strong>${Number(field.temperature)}°C</strong>
                </div>

                <div class="metric">
                    <small>Humidity</small>
                    <strong>${Number(field.humidity)}%</strong>
                </div>

                <div class="metric">
                    <small>Rainfall</small>
                    <strong>${Number(field.rainfall)} mm</strong>
                </div>

            </div>

            <div class="field-footer">

                <span>
                    💧 Irrigation:
                    ${escapeHTML(field.irrigation)}
                </span>

                <button
                    class="delete-btn"
                    onclick="deleteField(${Number(field.id)})"
                >
                    Archive Field
                </button>

            </div>

        </div>

    `).join("");
}


// ==========================================
// PHASE 4: LOAD ADVANCED ALERTS
// ==========================================

async function loadAdvancedAlerts(anomalies) {

    const requestId = ++advancedAlertRequestId;

    const results = await Promise.allSettled([
        Promise.resolve(anomalies),
        api("/api/alerts/statistics")
    ]);

    if (requestId !== advancedAlertRequestId) return;

    const anomalyResult = results[0];
    const statisticsResult = results[1];

    // Current environmental conditions

    if (anomalyResult.status === "fulfilled") {

        const data = anomalyResult.value;

        setText("normalFields", data.normal_fields);
        setText("warningFields", data.warning_fields);
        setText("criticalFields", data.critical_fields);

        // Update main dashboard counts using advanced detection

        setText("healthyFields", data.normal_fields);
        setText("activeAlerts", data.total_alerts);

        setText(
            "liveAlertSummary",
            `${data.total_alerts} active anomalies · ` +
            `${data.warning_alerts} warnings · ` +
            `${data.critical_alerts} critical`
        );

        updateAdvancedFieldStatuses(data.fields);

        renderAdvancedAlerts(data.fields);

        renderThresholdTable(data.fields);

    } else {

        setText("normalFields", "--");
        setText("warningFields", "--");
        setText("criticalFields", "--");

        setText(
            "liveAlertSummary",
            "Unable to load advanced environmental conditions."
        );

        document.getElementById("alertsList").textContent =
            anomalyResult.reason.message;

        document.getElementById("thresholdTableBody").innerHTML =
            '<tr><td colspan="6">Unable to load thresholds.</td></tr>';
    }

    // Historical alert statistics

    if (statisticsResult.status === "fulfilled") {

        const statistics = statisticsResult.value;

        renderAlertStatistics(statistics);

        updateAlertFieldSelector(
            currentFields,
            statistics.field_statistics
        );

    } else {

        setText("historicalTotal", "--");
        setText("historicalWarnings", "--");
        setText("historicalCritical", "--");

        setText(
            "alertStatisticsStatus",
            "Unable to load historical alert statistics."
        );

        document.getElementById("fieldAlertStatistics").innerHTML =
            '<tr><td colspan="2">Unable to load statistics.</td></tr>';

        document.getElementById("parameterAlertStatistics").innerHTML =
            '<tr><td colspan="2">Unable to load statistics.</td></tr>';

        updateAlertFieldSelector(currentFields, []);
    }

    await loadAlertHistory();
}


// ==========================================
// ADVANCED FIELD STATUS INDICATORS
// ==========================================

function updateAdvancedFieldStatuses(fields) {

    fields.forEach(field => {

        const element = document.getElementById(
            `fieldStatus-${field.field_id}`
        );

        if (!element) return;

        element.className =
            `status ${statusClass(field.status)}`;

        element.textContent = field.status;
    });
}


// ==========================================
// RENDER LIVE ENVIRONMENTAL ANOMALIES
// ==========================================

function renderAdvancedAlerts(fields) {

    const container =
        document.getElementById("alertsList");

    const alerts = fields.flatMap(field =>

        (field.alerts || []).map(alert => ({
            ...alert,
            field_name: field.field_name,
            crop: field.crop
        }))
    );

    // Critical alerts appear before warnings

    alerts.sort((a, b) => {

        const severityOrder = {
            Critical: 0,
            Warning: 1
        };

        return (
            (severityOrder[a.severity] ?? 2) -
            (severityOrder[b.severity] ?? 2)
        );
    });

    if (!alerts.length) {

        container.innerHTML = `

            <div class="advanced-alert-card normal-alert">

                <div class="advanced-alert-header">
                    <strong>✓ No unfavorable conditions detected</strong>
                    <span class="status healthy">Normal</span>
                </div>

            </div>

        `;

        return;
    }

    container.innerHTML = alerts.map(alert => `

        <div class="advanced-alert-card ${statusClass(alert.severity)}-alert">

            <div class="advanced-alert-header">

                <div>
                    <h3>${escapeHTML(alert.message)}</h3>

                    <p>
                        ${escapeHTML(alert.field_name)} ·
                        ${escapeHTML(alert.crop)}
                    </p>
                </div>

                <span class="status ${statusClass(alert.severity)}">
                    ${escapeHTML(alert.severity)}
                </span>

            </div>

            <div class="alert-reading-grid">

                <div class="alert-reading">
                    <small>Environmental Parameter</small>
                    <strong>
                        ${escapeHTML(alert.parameter)}
                    </strong>
                </div>

                <div class="alert-reading">
                    <small>Current Reading</small>
                    <strong>
                        ${escapeHTML(
                            formatAlertValue(
                                alert.value,
                                alert.parameter
                            )
                        )}
                    </strong>
                </div>

                <div class="alert-reading">
                    <small>Threshold</small>
                    <strong>
                        ${escapeHTML(
                            formatAlertValue(
                                alert.threshold,
                                alert.parameter
                            )
                        )}
                    </strong>
                </div>

            </div>

            <div class="alert-recommendation">
                <strong>Recommendation</strong>
                <p>
                    ${escapeHTML(alert.recommendation)}
                </p>
            </div>

        </div>

    `).join("");
}


// ==========================================
// CROP-SPECIFIC THRESHOLD TABLE
// ==========================================

function renderThresholdTable(fields) {

    const body =
        document.getElementById("thresholdTableBody");

    if (!fields.length) {

        body.innerHTML = `
            <tr>
                <td colspan="6">No agricultural fields available.</td>
            </tr>
        `;

        return;
    }

    body.innerHTML = fields.map(field => {

        const thresholds = field.thresholds || {};

        return `

            <tr>

                <td>${escapeHTML(field.field_name)}</td>

                <td>${escapeHTML(field.crop)}</td>

                <td>
                    ${escapeHTML(
                        formatThresholdRange(
                            thresholds.moisture,
                            "%"
                        )
                    )}
                </td>

                <td>
                    ${escapeHTML(
                        formatThresholdRange(
                            thresholds.temperature,
                            "°C"
                        )
                    )}
                </td>

                <td>
                    ${escapeHTML(
                        formatThresholdRange(
                            thresholds.humidity,
                            "%"
                        )
                    )}
                </td>

                <td>
                    <span class="status ${statusClass(field.status)}">
                        ${escapeHTML(field.status)}
                    </span>
                </td>

            </tr>

        `;

    }).join("");
}


// ==========================================
// HISTORICAL ALERT STATISTICS
// ==========================================

function renderAlertStatistics(data) {

    setText("historicalTotal", data.total_alerts);

    setText("historicalWarnings", data.warning_alerts);

    setText("historicalCritical", data.critical_alerts);

    setText(
        "alertStatisticsStatus",
        `Recorded active anomalies: ${data.active_alerts}. ` +
        "Historical totals include new alerts and severity changes."
    );

    const fieldBody =
        document.getElementById("fieldAlertStatistics");

    const parameterBody =
        document.getElementById("parameterAlertStatistics");

    const fieldStats = data.field_statistics || [];

    const parameterStats = data.parameter_statistics || [];

    fieldBody.innerHTML = fieldStats.length

        ? fieldStats.map(field => `

            <tr>
                <td>${escapeHTML(field.field_name)}</td>
                <td>${Number(field.total)}</td>
            </tr>

        `).join("")

        : '<tr><td colspan="2">No recorded alerts.</td></tr>';

    parameterBody.innerHTML = parameterStats.length

        ? parameterStats.map(parameter => `

            <tr>
                <td>${escapeHTML(parameter.parameter)}</td>
                <td>${Number(parameter.total)}</td>
            </tr>

        `).join("")

        : '<tr><td colspan="2">No recorded alerts.</td></tr>';
}


// ==========================================
// HISTORICAL ALERT FIELD SELECTOR
// ==========================================

function updateAlertFieldSelector(fields, historicalFields = []) {

    const selector =
        document.getElementById("alertFieldFilter");

    const previous = selector.value;

    const fieldMap = new Map();

    // Include historical records for deleted fields

    historicalFields.forEach(field => {

        fieldMap.set(
            String(field.field_id),
            field.field_name
        );
    });

    // Include all current agricultural fields

    fields.forEach(field => {

        fieldMap.set(
            String(field.id),
            field.name
        );
    });

    selector.innerHTML =
        '<option value="all">All Fields</option>';

    fieldMap.forEach((name, id) => {

        const option = document.createElement("option");

        option.value = id;
        option.textContent = name;

        selector.appendChild(option);
    });

    selector.value = fieldMap.has(previous)
        ? previous
        : "all";
}


// ==========================================
// LOAD HISTORICAL ALERT RECORDS
// ==========================================

async function loadAlertHistory() {

    const requestId = ++alertHistoryRequestId;

    const fieldId =
        document.getElementById("alertFieldFilter").value;

    const severity =
        document.getElementById("alertSeverityFilter").value;

    const parameter =
        document.getElementById("alertParameterFilter").value;

    const limit =
        document.getElementById("alertLimitFilter").value;

    const query = new URLSearchParams({
        field_id: fieldId,
        severity: severity,
        parameter: parameter,
        limit: limit
    });

    const body =
        document.getElementById("alertHistoryBody");

    try {

        const data = await api(
            `/api/alerts/history?${query.toString()}`
        );

        if (requestId !== alertHistoryRequestId) return;

        setText(
            "alertHistoryStatus",
            `Showing ${data.total_alerts} recorded alerts · ` +
            `${data.warning_alerts} warnings · ` +
            `${data.critical_alerts} critical`
        );

        const alerts = data.alerts || [];

        if (!alerts.length) {

            body.innerHTML = `
                <tr>
                    <td colspan="9">
                        No alert records match the selected filters.
                    </td>
                </tr>
            `;

            return;
        }

        body.innerHTML = alerts.map(alert => `

            <tr>

                <td class="alert-date">
                    ${escapeHTML(
                        formatAlertTimestamp(alert.timestamp)
                    )}
                </td>

                <td>${escapeHTML(alert.field_name)}</td>

                <td>${escapeHTML(alert.crop)}</td>

                <td>${escapeHTML(alert.parameter)}</td>

                <td>
                    ${escapeHTML(
                        formatAlertValue(
                            alert.value,
                            alert.parameter
                        )
                    )}
                </td>

                <td>
                    ${escapeHTML(
                        formatAlertValue(
                            alert.threshold,
                            alert.parameter
                        )
                    )}
                </td>

                <td>
                    <span class="status ${statusClass(alert.severity)}">
                        ${escapeHTML(alert.severity)}
                    </span>
                </td>

                <td>${escapeHTML(alert.message)}</td>

                <td class="history-recommendation">
                    ${escapeHTML(alert.recommendation)}
                </td>

            </tr>

        `).join("");

    } catch (error) {

        if (requestId !== alertHistoryRequestId) return;

        setText(
            "alertHistoryStatus",
            `Unable to load historical alerts: ${error.message}`
        );

        body.innerHTML = `
            <tr>
                <td colspan="9">Unable to load alert records.</td>
            </tr>
        `;
    }
}


// ==========================================
// PHASE 3: HISTORICAL ANALYTICS
// ==========================================

function updateFieldSelector(fields) {

    const selector =
        document.getElementById("historyField");

    const previous = selector.value;

    selector.innerHTML =
        '<option value="">Select field</option>';

    fields.forEach(field => {

        const option = document.createElement("option");

        option.value = field.id;
        option.textContent = field.name;

        selector.appendChild(option);
    });

    if (fields.some(field => String(field.id) === previous)) {

        selector.value = previous;

    } else if (fields.length) {

        selector.value = fields[0].id;
    }

    const mode =
        document.getElementById("historyMode").value;

    selector.disabled = mode === "compare";

    if (fields.length) {

        loadHistory();

    } else {

        historyRequestId++;

        destroyHistoryCharts();

        setAnalyticsStatus(
            "Add a field to begin collecting historical readings."
        );
    }
}

function setAnalyticsStatus(message) {

    setText("analyticsStatus", message);
}

function destroyHistoryCharts() {

    Object.values(historyCharts).forEach(chart => {
        chart.destroy();
    });

    historyCharts = {};
}

function formatHistoryLabel(timestamp) {

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return timestamp;
    }

    return date.toLocaleString([], {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit"
    });
}


// ==========================================
// LOAD HISTORICAL SENSOR DATA
// ==========================================

async function loadHistory() {

    const requestId = ++historyRequestId;

    const mode =
        document.getElementById("historyMode").value;

    const fieldId =
        document.getElementById("historyField").value;

    const limit =
        document.getElementById("historyLimit").value;

    const selector =
        document.getElementById("historyField");

    selector.disabled = mode === "compare";

    if (mode === "single" && !fieldId) {

        destroyHistoryCharts();

        setAnalyticsStatus(
            "Please select an agricultural field."
        );

        return;
    }

    if (!currentFields.length) {

        destroyHistoryCharts();

        setAnalyticsStatus(
            "No fields are available. Add a field first."
        );

        return;
    }

    setAnalyticsStatus(
        "Loading historical sensor readings..."
    );

    try {

        let fieldHistories = [];

        if (mode === "compare") {

            fieldHistories = await Promise.all(

                currentFields.map(async field => {

                    const history = await api(
                        `/api/history/${field.id}?limit=${limit}`
                    );

                    return {
                        field: field,
                        history: history
                    };
                })
            );

        } else {

            const field = currentFields.find(
                item => String(item.id) === String(fieldId)
            );

            if (!field) {

                setAnalyticsStatus(
                    "Selected field was not found."
                );

                return;
            }

            const history = await api(
                `/api/history/${fieldId}?limit=${limit}`
            );

            fieldHistories = [{
                field: field,
                history: history
            }];
        }

        if (requestId !== historyRequestId) return;

        const totalReadings = fieldHistories.reduce(
            (sum, item) => sum + item.history.length,
            0
        );

        if (!totalReadings) {

            destroyHistoryCharts();

            setAnalyticsStatus(
                "No historical readings yet. Click Refresh Sensors to generate readings."
            );

            return;
        }

        const timestamps = [
            ...new Set(
                fieldHistories.flatMap(item =>
                    item.history.map(
                        reading => reading.timestamp
                    )
                )
            )
        ].sort();

        const labels = timestamps.map(
            timestamp => formatHistoryLabel(timestamp)
        );

        const comparisonColors = [
            "#198754",
            "#2878c8",
            "#e67e22",
            "#8e44ad",
            "#16a6b6",
            "#c0392b"
        ];

        HISTORY_PARAMETERS.forEach(parameter => {

            const datasets = fieldHistories

                .filter(item => item.history.length > 0)

                .map((item, index) => {

                    const readingMap = new Map(

                        item.history.map(reading => [
                            reading.timestamp,
                            Number(reading[parameter.key])
                        ])
                    );

                    return {

                        label: item.field.name,

                        data: timestamps.map(timestamp =>
                            readingMap.has(timestamp)
                                ? readingMap.get(timestamp)
                                : null
                        ),

                        borderColor: mode === "compare"
                            ? comparisonColors[
                                index % comparisonColors.length
                            ]
                            : parameter.color,

                        backgroundColor: mode === "compare"
                            ? "transparent"
                            : parameter.fill,

                        fill: mode === "single",

                        tension: 0.3,

                        pointRadius: 2,

                        pointHoverRadius: 5,

                        borderWidth: 2,

                        spanGaps: true
                    };
                });

            if (historyCharts[parameter.key]) {

                const chart = historyCharts[parameter.key];

                chart.data.labels = labels;

                chart.data.datasets = datasets;

                chart.options.plugins.legend.display =
                    mode === "compare";

                chart.update("none");

                return;
            }

            const canvas = document.getElementById(
                parameter.canvas
            );

            historyCharts[parameter.key] = new Chart(canvas, {

                type: "line",

                data: {
                    labels: labels,
                    datasets: datasets
                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    animation: false,

                    interaction: {
                        mode: "index",
                        intersect: false
                    },

                    plugins: {

                        legend: {
                            display: mode === "compare",
                            position: "bottom"
                        },

                        tooltip: {

                            callbacks: {

                                label: context => {

                                    const unit =
                                        parameter.key === "temperature"
                                            ? "°C"
                                            : parameter.key === "rainfall"
                                                ? "mm"
                                                : "%";

                                    return `${context.dataset.label}: ${context.parsed.y} ${unit}`;
                                }
                            }
                        }
                    },

                    scales: {

                        y: {

                            beginAtZero:
                                parameter.key === "rainfall",

                            ...(parameter.min !== undefined
                                ? { min: parameter.min }
                                : {}),

                            ...(parameter.max !== undefined
                                ? { max: parameter.max }
                                : {})
                        },

                        x: {

                            ticks: {
                                maxTicksLimit: 8,
                                maxRotation: 0
                            }
                        }
                    }
                }
            });
        });

        const fieldDescription = mode === "compare"

            ? `comparison across ${fieldHistories.length} fields`

            : `field: ${fieldHistories[0].field.name}`;

        setAnalyticsStatus(
            `Showing ${totalReadings} readings (${fieldDescription}; up to ${limit} readings per field).`
        );

    } catch (error) {

        if (requestId === historyRequestId) {

            setAnalyticsStatus(
                `Unable to load analytics: ${error.message}`
            );

            console.error(error);
        }
    }
}


// ==========================================
// SENSOR SIMULATION
// ==========================================

async function simulateNow() {

    if (simulationRunning) return;

    simulationRunning = true;

    try {

        await api("/api/simulate", {
            method: "POST"
        });

        await loadDashboard();

    } catch (error) {

        console.error(error);
        alert(error.message);

    } finally {

        simulationRunning = false;
    }
}


// ==========================================
// ADD FIELD MODAL
// ==========================================

function openAddField() {

    document.getElementById("fieldModal")
        .classList.add("show");
}

function closeAddField() {

    document.getElementById("fieldModal")
        .classList.remove("show");
}


// ==========================================
// CREATE AGRICULTURAL FIELD
// ==========================================

document.getElementById("addFieldForm").addEventListener(

    "submit",

    async function(event) {

        event.preventDefault();

        const field = {

            name:
                document.getElementById("fieldName").value,

            crop:
                document.getElementById("cropType").value,

            area:
                document.getElementById("fieldArea").value,

            soil_type:
                document.getElementById("soilType").value
        };

        try {

            await api("/api/fields", {

                method: "POST",

                body: JSON.stringify(field)
            });

            this.reset();

            closeAddField();

            await loadDashboard();

        } catch (error) {

            alert(error.message);
        }
    }
);


// ==========================================
// DELETE AGRICULTURAL FIELD
// ==========================================

async function deleteField(id) {

    if (!confirm("Archive this field and remove it from the dashboard?")) {
        return;
    }

    try {

        await api(`/api/fields/${id}`, {
            method: "DELETE"
        });

        await loadDashboard();

    } catch (error) {

        alert(error.message);
    }
}


// ==========================================
// SMART IRRIGATION FIELD SELECTOR
// ==========================================

function updateIrrigationSelector(fields) {

    const selector =
        document.getElementById("irrigationField");

    const previous = selector.value;

    selector.innerHTML =
        '<option value="">Select field</option>';

    fields.forEach(field => {

        const option = document.createElement("option");

        option.value = field.id;

        option.textContent =
            field.name + " - " + field.crop;

        selector.appendChild(option);
    });

    if (fields.some(field => String(field.id) === previous)) {

        selector.value = previous;

    } else if (fields.length) {

        selector.value = fields[0].id;
    }
}


// ==========================================
// SMART IRRIGATION ANALYSIS
// ==========================================

async function analyzeIrrigation() {

    const fieldId =
        document.getElementById("irrigationField").value;

    const resultBox =
        document.getElementById("irrigationResult");

    if (!fieldId) {

        alert("Please select an agricultural field.");

        return;
    }

    resultBox.innerHTML =
        "<p>Calculating water requirements...</p>";

    try {

        const result = await api(
            `/api/irrigation/${fieldId}`
        );

        const required =
            result.status === "Required";

        resultBox.innerHTML = `

            <div>

                <span class="status ${required ? "critical" : "healthy"}">

                    ${required
                        ? "IRRIGATION REQUIRED"
                        : "IRRIGATION NOT REQUIRED"}

                </span>

                <h3 style="margin-top:15px">
                    ${escapeHTML(result.field_name)}
                </h3>

                <p style="font-size:12px;color:#7a8980;margin-top:5px">
                    ${escapeHTML(result.crop)} · Smart Irrigation Analysis
                </p>

            </div>

            <div class="irrigation-result-grid">

                <div class="irrigation-result-card">

                    <small>Estimated Water Requirement</small>

                    <h3>
                        ${Number(result.water_litres).toLocaleString("en-IN")} L
                    </h3>

                </div>

                <div class="irrigation-result-card">

                    <small>Water Requirement</small>

                    <h3>
                        ${result.water_cubic_metres} m³
                    </h3>

                </div>

                <div class="irrigation-result-card">

                    <small>Current Soil Moisture</small>

                    <h3>
                        ${result.soil_moisture}%
                    </h3>

                </div>

                <div class="irrigation-result-card">

                    <small>Moisture Threshold</small>

                    <h3>
                        ${result.trigger_threshold}%
                    </h3>

                </div>

                <div class="irrigation-result-card">

                    <small>Target Moisture</small>

                    <h3>
                        ${result.target_moisture}%
                    </h3>

                </div>

                <div class="irrigation-result-card">

                    <small>Effective Rainfall</small>

                    <h3>
                        ${result.effective_rainfall_mm} mm
                    </h3>

                </div>

            </div>

            <div class="irrigation-recommendation">

                <strong>Analysis:</strong>

                <p>${escapeHTML(result.reason)}</p>

                <br>

                <strong>Recommendation:</strong>

                <p>${escapeHTML(result.recommendation)}</p>

            </div>

        `;

    } catch (error) {

        resultBox.textContent = error.message;
    }
}


// ==========================================
// Never store the password in the build or in browser storage.
login.addEventListener("cancel", event => event.preventDefault());
login.showModal();
loginForm.addEventListener("submit", async event => {
    event.preventDefault();
    const button = loginForm.querySelector("button");
    const password = document.getElementById("password");
    button.disabled = true;
    setText("loginError", "");
    try {
        const credentials = document.getElementById("username").value.trim() + ":" + password.value;
        authorization = "Basic " + btoa(String.fromCharCode(...new TextEncoder().encode(credentials)));
        await loadDashboard();
        if (authorization) login.close();
    } catch (error) {
        authorization = "";
        setText("loginError", error.message);
    } finally {
        password.value = "";
        button.disabled = false;
    }
});
