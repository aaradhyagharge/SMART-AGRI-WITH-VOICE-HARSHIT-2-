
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

async function api(url, options = {}) {

    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json"
        },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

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

        updatePredictionSelectors(currentFields);

        await loadAdvancedAlerts();

        // Auto-load prediction for first field if available
        if (currentFields.length) {
            const firstFieldId = currentFields[0].id;
            document.getElementById("predictionField").value = firstFieldId;
            document.getElementById("trendField").value = firstFieldId;
            await loadPrediction();
            await loadTrends();
            await loadMultiFieldSummary();
        }

    } catch (error) {

        console.error(error);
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
                    Delete Field
                </button>

            </div>

        </div>

    `).join("");
}


// ==========================================
// PHASE 4: LOAD ADVANCED ALERTS
// ==========================================

async function loadAdvancedAlerts() {

    const requestId = ++advancedAlertRequestId;

    const results = await Promise.allSettled([
        api("/api/anomalies"),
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

    if (!confirm("Are you sure you want to delete this field?")) {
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
// PHASE 5: PREDICTIVE IRRIGATION & CROP RECOMMENDATIONS
// ==========================================

let predictionRequestId = 0;
let trendsRequestId = 0;
let multiFieldSummaryRequestId = 0;

// ------------------------------------------------------------------
// UPDATE PREDICTION FIELD SELECTORS
// ------------------------------------------------------------------

function updatePredictionSelectors(fields) {

    const predictionSelector = document.getElementById("predictionField");
    const trendSelector = document.getElementById("trendField");

    const prevPrediction = predictionSelector.value;
    const prevTrend = trendSelector.value;

    [predictionSelector, trendSelector].forEach(selector => {
        selector.innerHTML = '<option value="">Select field</option>';
        fields.forEach(field => {
            const option = document.createElement("option");
            option.value = field.id;
            option.textContent = field.name + " - " + field.crop;
            selector.appendChild(option);
        });
    });

    if (fields.some(f => String(f.id) === prevPrediction)) {
        predictionSelector.value = prevPrediction;
    } else if (fields.length) {
        predictionSelector.value = fields[0].id;
    }

    if (fields.some(f => String(f.id) === prevTrend)) {
        trendSelector.value = prevTrend;
    } else if (fields.length) {
        trendSelector.value = fields[0].id;
    }
}

// ------------------------------------------------------------------
// LOAD IRRIGATION PREDICTION
// ------------------------------------------------------------------

async function loadPrediction() {

    const requestId = ++predictionRequestId;

    const fieldId = document.getElementById("predictionField").value;
    const days = document.getElementById("predictionDays").value;

    if (!fieldId) {
        setText("predictionStatus", "Please select an agricultural field.");
        document.getElementById("predictionTableBody").innerHTML =
            '<tr><td colspan="9">Select a field and click Generate Forecast</td></tr>';
        document.getElementById("recommendationsContainer").innerHTML =
            '<p class="analytics-note">Select a field to view crop-specific recommendations.</p>';
        resetPredictionSummary();
        return;
    }

    setText("predictionStatus", "Generating irrigation forecast...");

    try {
        const [predictionResult, recommendationsResult] = await Promise.allSettled([
            api(`/api/prediction/${fieldId}?days=${days}`),
            api(`/api/recommendations/${fieldId}`)
        ]);

        if (requestId !== predictionRequestId) return;

        // Render prediction table
        if (predictionResult.status === "fulfilled") {
            renderPredictionTable(predictionResult.value);
            renderPredictionSummary(predictionResult.value);
        } else {
            setText("predictionStatus", `Unable to load prediction: ${predictionResult.reason.message}`);
            document.getElementById("predictionTableBody").innerHTML =
                '<tr><td colspan="9">Unable to load prediction data.</td></tr>';
            resetPredictionSummary();
        }

        // Render crop recommendations
        if (recommendationsResult.status === "fulfilled") {
            renderCropRecommendations(recommendationsResult.value);
        } else {
            document.getElementById("recommendationsContainer").innerHTML =
                '<p class="analytics-note">Unable to load crop recommendations.</p>';
        }

    } catch (error) {
        if (requestId !== predictionRequestId) return;
        setText("predictionStatus", `Unable to load prediction: ${error.message}`);
        console.error(error);
    }
}

// ------------------------------------------------------------------
// RENDER PREDICTION SUMMARY CARDS
// ------------------------------------------------------------------

function renderPredictionSummary(data) {
    const summary = data.summary || {};

    setText("predIrrigationDays", summary.irrigation_days ?? "--");
    setText("predTotalWater",
        summary.total_estimated_water_litres ?
        Number(summary.total_estimated_water_litres).toLocaleString("en-IN") + " L" : "-- L");
    setText("predMaxPriority", summary.max_priority ?? "--");
}

function resetPredictionSummary() {
    setText("predIrrigationDays", "--");
    setText("predTotalWater", "-- L");
    setText("predMaxPriority", "--");
}

// ------------------------------------------------------------------
// RENDER DAILY PREDICTION TABLE
// ------------------------------------------------------------------

function renderPredictionTable(data) {
    const body = document.getElementById("predictionTableBody");
    const predictions = data.daily_predictions || [];

    if (!predictions.length) {
        body.innerHTML = '<tr><td colspan="9">No prediction data available.</td></tr>';
        return;
    }

    body.innerHTML = predictions.map(pred => `
        <tr>
            <td>${escapeHTML(pred.date)}</td>
            <td>${Number(pred.predicted_moisture).toFixed(1)}%</td>
            <td>${Number(pred.predicted_temperature).toFixed(1)}°C</td>
            <td>${Number(pred.predicted_humidity).toFixed(1)}%</td>
            <td>${Number(pred.adjusted_trigger).toFixed(1)}%</td>
            <td>
                <span class="status ${pred.irrigation_needed ? 'critical' : 'healthy'}">
                    ${pred.irrigation_needed ? 'YES' : 'NO'}
                </span>
            </td>
            <td>
                <span class="status ${statusClass(pred.priority)}">
                    ${escapeHTML(pred.priority)}
                </span>
            </td>
            <td>${pred.irrigation_needed ? Number(pred.estimated_water_litres).toLocaleString("en-IN") : '0'}</td>
            <td>${pred.irrigation_needed ? Number(pred.estimated_water_m3).toFixed(2) : '0.00'}</td>
        </tr>
    `).join("");
}

// ------------------------------------------------------------------
// RENDER CROP RECOMMENDATIONS
// ------------------------------------------------------------------

function renderCropRecommendations(data) {
    const container = document.getElementById("recommendationsContainer");

    const recommendations = data.recommendations || [];
    const bestPractices = data.best_practices || [];
    const schedulingTips = data.scheduling_tips || [];
    const waterEfficiency = data.water_efficiency || {};
    const cropInfo = data.crop_info || {};

    let html = `
        <div class="alert-table-panel">
            <h3>${escapeHTML(data.crop)} on ${escapeHTML(data.soil_type)} Soil (${Number(data.area_acres).toFixed(2)} acres)</h3>
            <p style="font-size: 12px; color: #7a8980; margin-bottom: 15px;">
                Current Moisture: ${Number(data.current_moisture).toFixed(1)}% | Trigger: ${data.crop_config.trigger_threshold}% | Target: ${data.crop_config.target_moisture}%
            </p>
        </div>
    `;

    // Immediate recommendations
    if (recommendations.length) {
        html += `
            <div class="section-heading">
                <div><h3>Immediate Recommendations</h3></div>
            </div>
            <div class="alerts-list">
        `;

        recommendations.forEach(rec => {
            const priorityClass = rec.priority === "High" || rec.priority === "Critical" ? "critical" :
                                 rec.priority === "Medium" ? "warning" : "healthy";
            html += `
                <div class="advanced-alert-card ${priorityClass}-alert">
                    <div class="advanced-alert-header">
                        <div>
                            <h3>${escapeHTML(rec.title)}</h3>
                            <p>${escapeHTML(rec.message)}</p>
                        </div>
                        <span class="status ${priorityClass}">${escapeHTML(rec.priority)}</span>
                    </div>
                </div>
            `;
        });

        html += '</div>';
    }

    // Best practices
    if (bestPractices.length) {
        html += `
            <div class="section-heading">
                <div><h3>Water Efficiency Best Practices</h3></div>
            </div>
            <div class="alert-table-panel">
                <ul style="line-height: 2; font-size: 12px; color: var(--text);">
        `;
        bestPractices.forEach(practice => {
            html += `<li>${escapeHTML(practice)}</li>`;
        });
        html += '</ul></div>';
    }

    // Scheduling tips
    if (schedulingTips.length) {
        html += `
            <div class="section-heading">
                <div><h3>Irrigation Scheduling Tips</h3></div>
            </div>
            <div class="alert-table-panel">
                <ul style="line-height: 2; font-size: 12px; color: var(--text);">
        `;
        schedulingTips.forEach(tip => {
            html += `<li>${escapeHTML(tip)}</li>`;
        });
        html += '</ul></div>';
    }

    // Water efficiency summary
    html += `
        <div class="section-heading">
            <div><h3>Water Efficiency Summary</h3></div>
        </div>
        <div class="irrigation-panel">
            <div class="irrigation-result-grid">
                <div class="irrigation-result-card">
                    <small>Current Soil Efficiency</small>
                    <h3>${Number(waterEfficiency.current_soil_efficiency_pct || 0).toFixed(1)}%</h3>
                </div>
                <div class="irrigation-result-card">
                    <small>Reference Efficiency</small>
                    <h3>${Number(waterEfficiency.reference_efficiency_pct || 0).toFixed(1)}%</h3>
                </div>
                <div class="irrigation-result-card">
                    <small>Est. Savings per Irrigation</small>
                    <h3>${Number(waterEfficiency.estimated_savings_per_irrigation_litres || 0).toLocaleString("en-IN")} L</h3>
                </div>
                <div class="irrigation-result-card">
                    <small>Savings Percentage</small>
                    <h3>${Number(waterEfficiency.estimated_savings_percentage || 0).toFixed(1)}%</h3>
                </div>
            </div>
        </div>
    `;

    // Crop info
    if (Object.keys(cropInfo).length) {
        html += `
            <div class="section-heading">
                <div><h3>Crop Information: ${escapeHTML(data.crop)}</h3></div>
            </div>
            <div class="alert-table-panel">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 15px; font-size: 12px;">
        `;
        Object.entries(cropInfo).forEach(([key, value]) => {
            const label = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            const val = Array.isArray(value) ? value.join(', ') : value;
            html += `
                <div style="background: #f5f9f5; padding: 12px; border-radius: 8px;">
                    <small style="color: var(--muted);">${escapeHTML(label)}</small>
                    <p style="margin-top: 5px; font-weight: 600;">${escapeHTML(String(val))}</p>
                </div>
            `;
        });
        html += '</div></div>';
    }

    container.innerHTML = html;
}

// ------------------------------------------------------------------
// LOAD HISTORICAL TRENDS
// ------------------------------------------------------------------

async function loadTrends() {

    const requestId = ++trendsRequestId;

    const fieldId = document.getElementById("trendField").value;
    const days = document.getElementById("trendDays").value;

    if (!fieldId) {
        setText("trendsStatus", "Please select an agricultural field.");
        document.getElementById("trendsGrid").style.display = "none";
        return;
    }

    setText("trendsStatus", "Analyzing historical trends...");
    document.getElementById("trendsGrid").style.display = "grid";

    try {
        const result = await api(`/api/trends/${fieldId}?days=${days}`);

        if (requestId !== trendsRequestId) return;

        if (result.has_data) {
            renderTrends(result);
        } else {
            setText("trendsStatus", result.message || "Insufficient data for trend analysis.");
            document.getElementById("trendSummary").innerHTML = '<p>No trend data available.</p>';
            document.getElementById("trendDetails").innerHTML = '<p>No trend data available.</p>';
        }

    } catch (error) {
        if (requestId !== trendsRequestId) return;
        setText("trendsStatus", `Unable to load trends: ${error.message}`);
        console.error(error);
    }
}

// ------------------------------------------------------------------
// RENDER TREND ANALYSIS
// ------------------------------------------------------------------

function renderTrends(data) {
    const trends = data.trends || {};
    const period = data.period_days;
    const totalReadings = data.total_readings;

    setText("trendsStatus",
        `Analysis complete: ${totalReadings} readings over ${period} days. ` +
        `Latest: ${new Date(data.latest_reading?.timestamp || Date.now()).toLocaleDateString()}`
    );

    // Summary
    const trendSummary = document.getElementById("trendSummary");
    let summaryHtml = `
        <table class="alert-table" style="font-size: 12px;">
            <thead>
                <tr>
                    <th>Parameter</th>
                    <th>Trend</th>
                    <th>Avg</th>
                    <th>Min</th>
                    <th>Max</th>
                    <th>Change</th>
                    <th>Rate/Day</th>
                </tr>
            </thead>
            <tbody>
    `;

    Object.entries(trends).forEach(([param, trend]) => {
        if (trend.trend === "insufficient_data") return;

        const trendClass = trend.trend === "increasing" ? "critical" :
                          trend.trend === "decreasing" ? "warning" : "healthy";
        const trendIcon = trend.trend === "increasing" ? "↑" :
                         trend.trend === "decreasing" ? "↓" : "→";

        const unit = param === "temperature" ? "°C" : param === "rainfall" ? "mm" : "%";

        summaryHtml += `
            <tr>
                <td>${param.charAt(0).toUpperCase() + param.slice(1)}</td>
                <td><span class="status ${trendClass}">${trendIcon} ${escapeHTML(trend.trend)}</span></td>
                <td>${Number(trend.avg).toFixed(1)}${unit}</td>
                <td>${Number(trend.min).toFixed(1)}${unit}</td>
                <td>${Number(trend.max).toFixed(1)}${unit}</td>
                <td>${trend.total_change >= 0 ? '+' : ''}${Number(trend.total_change).toFixed(1)}${unit}</td>
                <td>${trend.rate_per_day >= 0 ? '+' : ''}${Number(trend.rate_per_day).toFixed(3)}${unit}/day</td>
            </tr>
        `;
    });

    summaryHtml += '</tbody></table>';
    trendSummary.innerHTML = summaryHtml;

    // Details
    const trendDetails = document.getElementById("trendDetails");
    let detailsHtml = `
        <div style="font-size: 12px; line-height: 1.8;">
            <p><strong>Period:</strong> ${period} days | <strong>Readings:</strong> ${totalReadings}</p>
            <p><strong>First Reading:</strong> ${data.first_reading ? new Date(data.first_reading.timestamp).toLocaleString() : 'N/A'}</p>
            <p><strong>Latest Reading:</strong> ${data.latest_reading ? new Date(data.latest_reading.timestamp).toLocaleString() : 'N/A'}</p>
            <hr style="margin: 15px 0;">
            <h4 style="margin-bottom: 10px;">Key Insights</h4>
            <ul>
    `;

    // Generate insights
    Object.entries(trends).forEach(([param, trend]) => {
        if (trend.trend === "insufficient_data") return;

        if (trend.trend === "decreasing" && param === "moisture") {
            detailsHtml += `<li>⚠ Soil moisture is decreasing at ${Math.abs(trend.rate_per_day).toFixed(2)}%/day - irrigation may be needed soon</li>`;
        } else if (trend.trend === "increasing" && param === "temperature") {
            detailsHtml += `<li>🌡 Temperature is rising at ${trend.rate_per_day.toFixed(2)}°C/day - increased evaporation expected</li>`;
        } else if (trend.trend === "decreasing" && param === "humidity") {
            detailsHtml += `<li>💨 Humidity is dropping at ${Math.abs(trend.rate_per_day).toFixed(2)}%/day - higher water demand likely</li>`;
        } else if (trend.trend === "increasing" && param === "rainfall") {
            detailsHtml += `<li>🌧 Rainfall trend is increasing - natural irrigation may reduce water requirements</li>`;
        } else if (trend.trend === "stable") {
            detailsHtml += `<li>✓ ${param.charAt(0).toUpperCase() + param.slice(1)} is stable - predictable conditions</li>`;
        }
    });

    detailsHtml += '</ul></div>';
    trendDetails.innerHTML = detailsHtml;
}

// ------------------------------------------------------------------
// LOAD MULTI-FIELD PREDICTION SUMMARY
// ------------------------------------------------------------------

async function loadMultiFieldSummary() {

    const requestId = ++multiFieldSummaryRequestId;

    const days = document.getElementById("summaryDays").value;

    setText("multiFieldSummaryStatus", "Loading multi-field irrigation summary...");

    try {
        const result = await api(`/api/prediction/summary?days=${days}`);

        if (requestId !== multiFieldSummaryRequestId) return;

        renderMultiFieldSummary(result);

    } catch (error) {
        if (requestId !== multiFieldSummaryRequestId) return;
        setText("multiFieldSummaryStatus", `Unable to load summary: ${error.message}`);
        console.error(error);
    }
}

// ------------------------------------------------------------------
// RENDER MULTI-FIELD SUMMARY
// ------------------------------------------------------------------

function renderMultiFieldSummary(data) {
    const body = document.getElementById("multiFieldSummaryBody");
    const fields = data.field_predictions || [];

    setText("multiFieldSummaryStatus",
        `${data.total_fields} fields | ${data.fields_needing_irrigation} need irrigation | ` +
        `Total: ${Number(data.total_estimated_water_litres).toLocaleString("en-IN")} L (${data.total_estimated_water_m3} m³) over ${data.prediction_period_days} days`
    );

    if (!fields.length) {
        body.innerHTML = '<tr><td colspan="6">No fields available.</td></tr>';
        return;
    }

    body.innerHTML = fields.map(field => `
        <tr>
            <td>${escapeHTML(field.field_name)}</td>
            <td>${escapeHTML(field.crop)}</td>
            <td>${field.irrigation_days}</td>
            <td>${Number(field.total_water_litres).toLocaleString("en-IN")}</td>
            <td>${Number(field.total_water_m3).toFixed(2)}</td>
            <td>
                <span class="status ${statusClass(field.max_priority)}">
                    ${escapeHTML(field.max_priority)}
                </span>
            </td>
        </tr>
    `).join("");
}


// ==========================================
// INITIAL DASHBOARD LOADING
// ==========================================

loadDashboard();


// ==========================================
// AUTOMATIC SENSOR SIMULATION
// EVERY 5 SECONDS
// ==========================================

setInterval(async () => {

    await simulateNow();

}, 5000);
