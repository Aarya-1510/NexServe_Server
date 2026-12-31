
console.log("NEXSERVE SERVER FILE LOADED");

const express = require("express");
const fs = require("fs");
const path = require("path");
const { randomUUID } = require("crypto");

const app = express();
const PORT = process.env.PORT || 3000;

const DATA_DIR = __dirname;

// ==========================================
// FILE STORAGE
// ==========================================

const FILES = {
    cpu: path.join(DATA_DIR, "cpu-history.json"),
    memory: path.join(DATA_DIR, "memory-history.json"),
    requests: path.join(DATA_DIR, "request-history.json"),
    load: path.join(DATA_DIR, "load-results.json"),
    errors: path.join(DATA_DIR, "error-history.json")
};

const HISTORY_LIMIT = 100;
const MONITOR_INTERVAL = 5000;

// ==========================================
// DATA STORAGE FUNCTIONS
// ==========================================

function loadHistory(file) {
    try {
        if (fs.existsSync(file)) {
            const data = JSON.parse(fs.readFileSync(file, "utf8"));
            return Array.isArray(data) ? data : [];
        }
    } catch (error) {
        console.log(`Unable to load ${path.basename(file)}: ${error.message}`);
    }

    return [];
}

function saveHistory(file, data) {
    try {
        fs.writeFileSync(file, JSON.stringify(data, null, 2));
    } catch (error) {
        console.log(`Unable to save ${path.basename(file)}: ${error.message}`);
    }
}

function addHistory(data, file, entry) {
    data.push(entry);

    if (data.length > HISTORY_LIMIT) {
        data.shift();
    }

    saveHistory(file, data);
}

// ==========================================
// MONITORING VARIABLES
// ==========================================

let totalRequests = 0;
let successfulRequests = 0;
let failedRequests = 0;
let totalResponseTime = 0;

let methodCounts = {
    GET: 0,
    POST: 0,
    PUT: 0,
    DELETE: 0
};

let responseTimes = [];
let recentRequestTimes = [];

// Load existing history

let cpuHistory = loadHistory(FILES.cpu);
let memoryHistory = loadHistory(FILES.memory);
let requestHistory = loadHistory(FILES.requests);
let errorHistory = loadHistory(FILES.errors);

let totalErrors = errorHistory.length;

let previousCpuUsage = process.cpuUsage();
let previousCpuTime = process.hrtime.bigint();

// ==========================================
// ERROR RECORDING FUNCTION
// ==========================================

function recordError(req, statusCode, message) {

    const errorEntry = {
        errorId: randomUUID(),
        requestId: req.requestId || "Unknown",
        timestamp: new Date().toISOString(),
        method: req.method,
        url: req.originalUrl,
        statusCode: statusCode,
        message: message || "Unknown error"
    };

    totalErrors++;

    addHistory(
        errorHistory,
        FILES.errors,
        errorEntry
    );

    console.log(
        `[ERROR] ${statusCode} | ${req.method} ${req.originalUrl} | ${errorEntry.message}`
    );

    return errorEntry;
}

// ==========================================
// REQUEST ID MIDDLEWARE
// ==========================================

app.use((req, res, next) => {
    req.requestId = randomUUID();
    res.setHeader("X-Request-ID", req.requestId);
    next();
});

// ==========================================
// BODY PARSING
// ==========================================

app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

// ==========================================
// REQUEST MONITORING MIDDLEWARE
// ==========================================

app.use((req, res, next) => {

    const excludedPaths = [
        "/api/performance",
        "/api/cpu-history",
        "/api/memory-history",
        "/api/request-history",
        "/api/load-history",
        "/api/error-history",
        "/api/server-info"
    ];

    if (excludedPaths.includes(req.path)) {
        return next();
    }

    const startTime = Date.now();

    totalRequests++;
    recentRequestTimes.push(startTime);

    if (methodCounts[req.method] !== undefined) {
        methodCounts[req.method]++;
    }

    console.log(
        `[${req.requestId}] ${req.method} ${req.originalUrl} - Request received`
    );

    res.on("finish", () => {

        const responseTime = Date.now() - startTime;

        totalResponseTime += responseTime;
        responseTimes.push(responseTime);

        if (responseTimes.length > HISTORY_LIMIT) {
            responseTimes.shift();
        }

        const successful =
            res.statusCode >= 200 && res.statusCode < 400;

        if (successful) {
            successfulRequests++;
        } else {
            failedRequests++;

            if (!req.errorRecorded) {
                req.errorRecorded = true;

                recordError(
                    req,
                    res.statusCode,
                    `HTTP ${res.statusCode} response`
                );
            }
        }

        const entry = {
            requestId: req.requestId,
            timestamp: new Date().toISOString(),
            method: req.method,
            url: req.originalUrl,
            statusCode: res.statusCode,
            responseTime,
            result: successful ? "Success" : "Failed"
        };

        addHistory(requestHistory, FILES.requests, entry);

        console.log(
            `[${req.requestId}] Status: ${res.statusCode} | Response: ${responseTime} ms`
        );
    });

    next();
});

// ==========================================
// CPU MONITORING
// ==========================================

function getCPUUsage() {

    const currentCpuUsage = process.cpuUsage();
    const currentCpuTime = process.hrtime.bigint();

    const cpuUsed =
        (currentCpuUsage.user - previousCpuUsage.user) +
        (currentCpuUsage.system - previousCpuUsage.system);

    const elapsedTime =
        Number(currentCpuTime - previousCpuTime) / 1000;

    let percentage = 0;

    if (elapsedTime > 0) {
        percentage = (cpuUsed / elapsedTime) * 100;
    }

    previousCpuUsage = currentCpuUsage;
    previousCpuTime = currentCpuTime;

    return Number(percentage.toFixed(2));
}

// ==========================================
// AUTOMATIC SYSTEM MONITORING
// ==========================================

function collectSystemMetrics() {

    const timestamp = new Date().toISOString();

    const cpuUsage = getCPUUsage();
    const memory = process.memoryUsage();

    addHistory(cpuHistory, FILES.cpu, {
        timestamp,
        cpuUsage
    });

    addHistory(memoryHistory, FILES.memory, {
        timestamp,
        rss: Number((memory.rss / 1024 / 1024).toFixed(2)),
        heapUsed: Number((memory.heapUsed / 1024 / 1024).toFixed(2)),
        heapTotal: Number((memory.heapTotal / 1024 / 1024).toFixed(2))
    });
}

collectSystemMetrics();

const monitoringTimer = setInterval(
    collectSystemMetrics,
    MONITOR_INTERVAL
);

// ==========================================
// RPS CALCULATION
// ==========================================

function getRequestsPerSecond() {

    const now = Date.now();
    const oneMinuteAgo = now - 60000;

    recentRequestTimes = recentRequestTimes.filter(
        time => time >= oneMinuteAgo
    );

    return Number((recentRequestTimes.length / 60).toFixed(2));
}

// ==========================================
// BASIC ROUTES
// ==========================================

app.get("/about", (req, res) => {
    res.send(
        "<h1>About NexServe</h1><p>A lightweight web server built using Node.js and Express.js.</p>"
    );
});

app.get("/status", (req, res) => {
    res.send(
        "<h1>Server Status</h1><p>NexServe is currently running.</p>"
    );
});

// ==========================================
// HEALTH CHECK
// ==========================================

app.get("/health", (req, res) => {

    const memory = process.memoryUsage();

    res.status(200).json({
        success: true,
        server: "NexServe",
        status: "Healthy",
        uptime: process.uptime().toFixed(2) + " seconds",
        memoryUsage: {
            rss: (memory.rss / 1024 / 1024).toFixed(2) + " MB",
            heapUsed: (memory.heapUsed / 1024 / 1024).toFixed(2) + " MB"
        },
        timestamp: new Date().toISOString()
    });
});

// ==========================================
// POST ROUTE
// ==========================================

app.post("/api/message", (req, res) => {

    const { message } = req.body;

    if (!message || typeof message !== "string" || !message.trim()) {
        return res.status(400).json({
            success: false,
            message: "A valid message is required"
        });
    }

    res.status(200).json({
        success: true,
        message: "NexServe POST route is working!",
        receivedData: message
    });
});

// ==========================================
// PUT ROUTE
// ==========================================

app.put("/api/message", (req, res) => {

    const { message } = req.body;

    if (!message || typeof message !== "string" || !message.trim()) {
        return res.status(400).json({
            success: false,
            message: "A valid message is required for update"
        });
    }

    res.status(200).json({
        success: true,
        message: "NexServe PUT route is working!",
        updatedData: message
    });
});

// ==========================================
// DELETE ROUTE
// ==========================================

app.delete("/api/message", (req, res) => {

    res.status(200).json({
        success: true,
        message: "Delete request received!"
    });
});

// ==========================================
// SLOW REQUEST
// ==========================================

app.get("/slow", (req, res) => {

    console.log(`[${req.requestId}] Slow request started`);

    setTimeout(() => {
        res.send("Slow request completed successfully!");
        console.log(`[${req.requestId}] Slow request finished`);
    }, 5000);
});

// ==========================================
// ERROR TEST
// ==========================================

app.get("/error-test", (req, res) => {

    res.status(500).json({
        success: false,
        message: "Simulated server error"
    });
});

// ==========================================
// PERFORMANCE API
// ==========================================

app.get("/api/performance", (req, res) => {

    const completedRequests =
        successfulRequests + failedRequests;

    const averageResponseTime = completedRequests > 0
        ? totalResponseTime / completedRequests
        : 0;

    const memory = process.memoryUsage();

    res.status(200).json({

        server: "NexServe",

        totalRequests,
        completedRequests,
        successfulRequests,
        failedRequests,
        totalErrors,

        successRate: completedRequests > 0
            ? Number((successfulRequests / completedRequests * 100).toFixed(2))
            : 0,

        failureRate: completedRequests > 0
            ? Number((failedRequests / completedRequests * 100).toFixed(2))
            : 0,

        averageResponseTime:
            averageResponseTime.toFixed(2) + " ms",

        requestsPerSecond: getRequestsPerSecond(),

        cpuUsage:
            cpuHistory.length > 0
                ? cpuHistory[cpuHistory.length - 1].cpuUsage + "%"
                : "0%",

        methodStatistics: methodCounts,

        uptime: process.uptime().toFixed(2) + " seconds",

        memoryUsage: {
            rss: (memory.rss / 1024 / 1024).toFixed(2) + " MB",
            heapUsed: (memory.heapUsed / 1024 / 1024).toFixed(2) + " MB",
            heapTotal: (memory.heapTotal / 1024 / 1024).toFixed(2) + " MB"
        },

        timestamp: new Date().toISOString()
    });
});

// ==========================================
// CPU HISTORY API
// ==========================================

app.get("/api/cpu-history", (req, res) => {

    res.json({
        success: true,
        totalReadings: cpuHistory.length,
        history: cpuHistory
    });
});

// ==========================================
// MEMORY HISTORY API
// ==========================================

app.get("/api/memory-history", (req, res) => {

    res.json({
        success: true,
        totalReadings: memoryHistory.length,
        history: memoryHistory
    });
});

// ==========================================
// REQUEST HISTORY API
// ==========================================

app.get("/api/request-history", (req, res) => {

    res.json({
        success: true,
        totalRequests: requestHistory.length,
        history: [...requestHistory].reverse()
    });
});

// ==========================================
// LOAD TEST HISTORY API
// ==========================================

app.get("/api/load-history", (req, res) => {

    const results = loadHistory(FILES.load);

    res.json({
        success: true,
        totalTests: results.length,
        results
    });
});

// ==========================================
// ERROR HISTORY API
// ==========================================

app.get("/api/error-history", (req, res) => {

    res.json({
        success: true,
        totalErrors,
        storedErrors: errorHistory.length,
        history: [...errorHistory].reverse()
    });
});

// ==========================================
// SERVER INFORMATION
// ==========================================

app.get("/api/server-info", (req, res) => {

    res.json({

        success: true,
        server: "NexServe",

        technology: {
            runtime: "Node.js",
            framework: "Express.js"
        },

        environment: process.env.NODE_ENV || "development",
        nodeVersion: process.version,
        platform: process.platform,
        architecture: process.arch,
        processId: process.pid
    });
});

// ==========================================
// 404 HANDLER
// ==========================================

app.use((req, res) => {

    res.status(404).json({
        success: false,
        message: "Route not found",
        requestedURL: req.originalUrl
    });
});

// ==========================================
// CENTRAL ERROR HANDLER
// ==========================================

app.use((err, req, res, next) => {

    const statusCode = err.status || err.statusCode || 500;

    if (!req.errorRecorded) {

        req.errorRecorded = true;

        recordError(
            req,
            statusCode,
            err.message || "Internal Server Error"
        );
    }

    res.status(statusCode).json({

        success: false,

        message: statusCode === 400
            ? "Invalid JSON format"
            : "Internal Server Error",

        requestId: req.requestId
    });
});

// ==========================================
// START SERVER
// ==========================================

const server = app.listen(PORT, "0.0.0.0", () => {

    console.log("--------------------------------");
    console.log("NexServe Server Started");
    console.log(`Server Port: ${PORT}`);
    console.log("--------------------------------");

});

// ==========================================
// GRACEFUL SHUTDOWN
// ==========================================

function shutdown(signal) {

    console.log(`\n${signal} received.`);
    console.log("Closing NexServe server...");

    clearInterval(monitoringTimer);

    server.close(() => {

        console.log("All active requests completed.");
        console.log("NexServe server shut down successfully.");

        process.exit(0);
    });
}

process.on("SIGINT", () => shutdown("SIGINT"));
process.on("SIGTERM", () => shutdown("SIGTERM"));
