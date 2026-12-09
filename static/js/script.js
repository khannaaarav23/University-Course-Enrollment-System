/* =============================================================
   SRM ENROLLMENT SYSTEM — script.js
   Handles: CAPTCHA, Timer, Validation, Toast, Hostel, Transport
   ============================================================= */

/* ── CAPTCHA LOADER ─────────────────────────────────────────── */
function loadCaptcha() {
    const container = document.getElementById("captcha-container");
    const question  = document.getElementById("captcha-question");
    const input     = document.getElementById("captcha-input");

    if (!container) return;

    container.style.display = "block";
    if (question) question.textContent = "Loading…";
    if (input)    input.value = "";   // clear old answer

    fetch("/generate_captcha?t=" + Date.now())
        .then(res => res.json())
        .then(data => {
            if (question) question.textContent = "Solve: " + data.question + " = ?";
        })
        .catch(() => {
            if (question) question.textContent = "Error — please refresh the page.";
        });
}

/* ── ON PAGE LOAD ───────────────────────────────────────────── */
window.addEventListener("load", function () {
    loadCaptcha();

    // Start exam timer if on exam page
    if (document.getElementById("examForm")) {
        startTimer(1800);   // 30 minutes
    }

    // Auto-dismiss flash messages after 5 seconds
    document.querySelectorAll(".flash").forEach(function(el) {
        setTimeout(function() {
            el.style.transition = "opacity 0.5s";
            el.style.opacity = "0";
            setTimeout(function() { el.remove(); }, 600);
        }, 5000);
    });
});

/* ── REGISTER VALIDATION ────────────────────────────────────── */
function validateRegister() {
    const tenth   = parseFloat(document.getElementById("tenth").value);
    const twelfth = parseFloat(document.getElementById("twelfth").value);

    if (isNaN(tenth) || tenth < 0 || tenth > 100) {
        alert("Please enter a valid 10th percentage (0–100)."); return false;
    }
    if (tenth < 50) {
        alert("Minimum 50% required in 10th grade for eligibility."); return false;
    }
    if (isNaN(twelfth) || twelfth < 0 || twelfth > 100) {
        alert("Please enter a valid 12th percentage (0–100)."); return false;
    }
    if (twelfth < 60) {
        alert("Minimum 60% required in 12th grade for SRM admission."); return false;
    }
    return true;
}

/* ── COURSE / BRANCH REQUEST (AJAX) ─────────────────────────── */
async function requestCourse(course) {
    if (!confirm("Request branch change to: " + course + "?")) return;
    try {
        const res  = await fetch("/change_branch", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ branch: course })
        });
        const data = await res.json();
        if (res.ok) {
            showToast(data.message || "Branch updated!", "success");
            setTimeout(() => location.reload(), 1400);
        } else {
            showToast(data.error || "Error updating branch.", "error");
        }
    } catch (err) {
        showToast("Network error: " + err, "error");
    }
}

/* ── HOSTEL SELECTION ───────────────────────────────────────── */
function selectHostel(type) {
    if (!confirm("Confirm hostel selection: " + type + "?")) return;
    document.getElementById("hostel_type").value = type;

    // Highlight selected card
    document.querySelectorAll(".facility-card").forEach(c => c.classList.remove("selected"));
    event.currentTarget.classList.add("selected");

    document.getElementById("hostelForm").submit();
}

/* ── TRANSPORT SELECTION ────────────────────────────────────── */
function transportSelected(city) {
    if (!confirm("Confirm transport route: " + city + "?")) return;
    document.getElementById("transport_type").value = city;

    // Highlight selected card
    document.querySelectorAll(".facility-card").forEach(c => c.classList.remove("selected"));
    event.currentTarget.classList.add("selected");

    document.getElementById("transportForm").submit();
}

/* ── EXAM TIMER ─────────────────────────────────────────────── */
function startTimer(duration) {
    let remaining = duration;
    const el = document.getElementById("timer");

    const interval = setInterval(function () {
        const m = Math.floor(remaining / 60);
        const s = remaining % 60;

        if (el) {
            el.textContent = String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
            if (remaining <= 300) {
                el.style.color = "#dc3545";   // red in last 5 min
                el.style.animation = remaining % 2 === 0 ? "none" : "";
            }
        }

        if (--remaining < 0) {
            clearInterval(interval);
            alert("⏰ Time is up! Your exam is being submitted automatically.");
            const form = document.getElementById("examForm");
            if (form) form.submit();
        }
    }, 1000);
}

/* ── PRINT ──────────────────────────────────────────────────── */
function printPage() {
    window.print();
}

/* ── TOAST NOTIFICATION ─────────────────────────────────────── */
function showToast(msg, type) {
    // Remove any existing toasts
    document.querySelectorAll(".srm-toast").forEach(t => t.remove());

    const t = document.createElement("div");
    t.className = "srm-toast";
    t.textContent = (type === "success" ? "✓ " : "✕ ") + msg;

    Object.assign(t.style, {
        position:     "fixed",
        bottom:       "24px",
        right:        "24px",
        background:   type === "error" ? "#dc3545" : "#002147",
        color:        "#fff",
        padding:      "14px 24px",
        borderRadius: "10px",
        fontSize:     "14px",
        fontWeight:   "600",
        fontFamily:   "inherit",
        boxShadow:    "0 6px 24px rgba(0,0,0,0.25)",
        zIndex:       "9999",
        maxWidth:     "380px",
        lineHeight:   "1.5",
        transition:   "opacity 0.35s, transform 0.35s",
        opacity:      "0",
        transform:    "translateY(10px)"
    });

    document.body.appendChild(t);

    // Fade in
    requestAnimationFrame(() => {
        t.style.opacity   = "1";
        t.style.transform = "translateY(0)";
    });

    // Fade out after 3.2 s
    setTimeout(() => {
        t.style.opacity   = "0";
        t.style.transform = "translateY(10px)";
        setTimeout(() => t.remove(), 400);
    }, 3200);
}
