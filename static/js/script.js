// ======================================================
// CARE ROUTE MAIN JS ENGINE
// ======================================================

let chart = null;


// ---------------- SAFE ELEMENT ----------------
function el(id){
    return document.getElementById(id);
}


// ======================================================
// HEALTH SCORE CALCULATION (Activity Page)
// ======================================================
function calculateHealth(){

    if(!el("healthScore")) return;

    let steps = Number(el("steps")?.value)||0;
    let sleep = Number(el("sleep")?.value)||0;
    let water = Number(el("water")?.value)||0;
    let stress = Number(el("stress")?.value)||0;

    let score =
        50 +
        (steps/1000) +
        (sleep*2) +
        (water*2) -
        (stress*2);

    score = Math.max(0,
        Math.min(100, Math.round(score)));

    el("healthScore").innerText = score;

    updateChart(score);
}


// ======================================================
// CHART UPDATE
// ======================================================
function updateChart(score){

    let canvas = el("scoreChart");
    if(!canvas) return;

    if(!chart){

        chart = new Chart(canvas,{
            type:"doughnut",
            data:{
                labels:["Health","Risk"],
                datasets:[{
                    data:[score,100-score],
                    borderWidth:0
                }]
            },
            options:{
                cutout:"70%"
            }
        });

    }else{
        chart.data.datasets[0].data =
            [score,100-score];
        chart.update();
    }
}


// ======================================================
// SAVE DAILY ACTIVITY
// ======================================================
function saveActivity(){

    let data={
        steps:el("steps").value,
        sleep:el("sleep").value,
        water:el("water").value,
        stress:el("stress").value,
        heart_rate:el("heart_rate").value,
        calories:el("calories").value,
        smoking:el("smoking").value
    };

    fetch("/save_activity",{
        method:"POST",
        headers:{
            "Content-Type":"application/json"
        },
        body:JSON.stringify(data)
    })
    .then(res=>res.json())
    .then(()=>{
        alert("Activity Saved ✅");
    });
}


// ======================================================
// SAVE DIGITAL TWIN PROFILE
// ======================================================
function saveProfile(){

    let data={
        age:el("age").value,
        gender:el("gender").value,
        height:el("height").value,
        weight:el("weight").value,
        blood_group:el("blood_group").value,
        diabetes:el("diabetes").value,
        hypertension:el("hypertension").value,
        heart_disease:el("heart_disease").value
    };

    fetch("/save_profile",{
        method:"POST",
        headers:{
            "Content-Type":"application/json"
        },
        body:JSON.stringify(data)
    })
    .then(res=>res.json())
    .then(()=>{
        alert("Digital Twin Updated ✅");
    });
}


// ======================================================
// LOAD AI RISK (Dashboard)
// ======================================================
function loadAIRisk(){

    if(!el("aiRisk")) return;

    fetch("/predict_risk")
    .then(res=>res.json())
    .then(data=>{
        el("aiRisk").innerText =
            data.risk + "%";
    });
}


// ======================================================
// AUTO INITIALIZATION
// ======================================================
window.onload=function(){

    document
    .querySelectorAll("input,select")
    .forEach(e=>{
        e.addEventListener(
            "input",
            calculateHealth
        );
    });

    calculateHealth();
    loadAIRisk();
};