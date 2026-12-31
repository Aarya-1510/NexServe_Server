
const fs = require("fs");
const path = require("path");

const RESULTS_FILE = path.join(__dirname, "load-results.json");

const TOTAL_REQUESTS = 100;
const SERVER_URL = "http://localhost:3000/health";

// ==========================================
// SEND INDIVIDUAL REQUEST
// ==========================================

async function sendRequest(requestNumber) {

    const startTime = performance.now();

    try {

        const response = await fetch(SERVER_URL);

        await response.json();

        const responseTime = performance.now() - startTime;

        return {
            request: requestNumber,
            status: response.status,
            result: response.ok ? "Success" : "Failed",
            responseTime: responseTime.toFixed(2) + " ms"
        };

    } catch (error) {

        console.log(
            `Request ${requestNumber} failed: ${error.message}`
        );

        return {
            request: requestNumber,
            status: "Connection Error",
            result: "Failed",
            responseTime: "N/A"
        };

    }
}

// ==========================================
// RUN LOAD TEST
// ==========================================

async function runLoadTest() {

    console.log("--------------------------------");
    console.log("NEXSERVE LOAD TEST");
    console.log("--------------------------------");

    console.log(`Target URL: ${SERVER_URL}`);
    console.log(`Total Requests: ${TOTAL_REQUESTS}`);
    console.log("Starting load test...\n");

    const startTime = performance.now();

    const results = await Promise.all(
        Array.from(
            { length: TOTAL_REQUESTS },
            (_, index) => sendRequest(index + 1)
        )
    );

    const totalTime = performance.now() - startTime;

    // ==========================================
    // CALCULATE RESULTS
    // ==========================================

    const successfulResults = results.filter(
        result => result.result === "Success"
    );

    const successful = successfulResults.length;

    const failed = TOTAL_REQUESTS - successful;

    const failurePercentage =
        (failed / TOTAL_REQUESTS) * 100;

    const averageResponseTime = successful > 0
        ? successfulResults.reduce(
            (total, result) =>
                total + parseFloat(result.responseTime),
            0
        ) / successful
        : 0;

    const requestsPerSecond =
        successful / (totalTime / 1000);

    // ==========================================
    // CREATE TEST RESULT
    // ==========================================

    const testResult = {

        date: new Date().toLocaleString(),

        totalRequests: TOTAL_REQUESTS,

        successfulRequests: successful,

        failedRequests: failed,

        failurePercentage: failurePercentage.toFixed(2),

        averageResponseTime: averageResponseTime.toFixed(2),

        totalExecutionTime: totalTime.toFixed(2),

        requestsPerSecond: requestsPerSecond.toFixed(2)

    };

    // ==========================================
    // SAVE RESULTS
    // ==========================================

    let previousResults = [];

    if (fs.existsSync(RESULTS_FILE)) {

        try {

            previousResults = JSON.parse(
                fs.readFileSync(RESULTS_FILE, "utf8")
            );

            if (!Array.isArray(previousResults)) {
                previousResults = [];
            }

        } catch (error) {

            console.log("Previous history file is invalid.");
            console.log("Starting a new test history.");

            previousResults = [];

        }

    }

    previousResults.push(testResult);

    fs.writeFileSync(
        RESULTS_FILE,
        JSON.stringify(previousResults, null, 2)
    );

    // ==========================================
    // DISPLAY RESULTS
    // ==========================================

    console.log("\nLOAD TEST RESULT SAVED SUCCESSFULLY!");

    console.table(results);

    console.log("\n--------------------------------");
    console.log("LOAD TEST SUMMARY");
    console.log("--------------------------------");

    console.log("Total Requests:", TOTAL_REQUESTS);

    console.log("Successful Requests:", successful);

    console.log("Failed Requests:", failed);

    console.log(
        "Failure Percentage:",
        failurePercentage.toFixed(2) + "%"
    );

    console.log(
        "Total Execution Time:",
        totalTime.toFixed(2) + " ms"
    );

    console.log(
        "Average Response Time:",
        successful > 0
            ? averageResponseTime.toFixed(2) + " ms"
            : "N/A"
    );

    console.log(
        "Successful Requests Per Second:",
        requestsPerSecond.toFixed(2)
    );

    console.log("--------------------------------");

}

// ==========================================
// START TEST
// ==========================================

runLoadTest();
