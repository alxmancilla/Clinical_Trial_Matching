"""
Clinical Trial Matching — Streamlit Demo UI
"""
import streamlit as st
import asyncio
import threading
from datetime import datetime

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="Clinical Trial Matching",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Async bridge ──────────────────────────────────────────────────────────────
# Streamlit's server may use uvloop, which nest_asyncio cannot patch.
# Instead we spin up a single background thread with a plain asyncio event loop
# and submit all coroutines to it via run_coroutine_threadsafe.  The loop (and
# the MongoDB connection inside it) persists for the lifetime of the process.

class _AsyncRunner:
    """Persistent background event loop for running async code from sync Streamlit callbacks."""

    def __init__(self):
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro):
        """Submit a coroutine and block until it completes."""
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result()


@st.cache_resource
def _runner() -> _AsyncRunner:
    """One runner (and one event loop) shared across all Streamlit reruns."""
    return _AsyncRunner()


def run_async(coro):
    return _runner().run(coro)


# ── App imports ───────────────────────────────────────────────────────────────
from app.db.mongo_client import mongodb_client
from app.data.seed_patients import get_demo_patients
from app.data.seed_trials import get_demo_trials
from app.services.vector_service import vector_service
from app.services.matching_service import matching_service
from app.db.models import HealthcareEvent, EventType

# ── Session state defaults ────────────────────────────────────────────────────
_defaults = {
    "connected": False,
    "seeded": False,
    "event_idx": 0,       # how many demo events have been fired
    "event_log": [],      # list of log-entry dicts
}
for _k, _v in _defaults.items():
    st.session_state.setdefault(_k, _v)

# ── Demo event sequence ───────────────────────────────────────────────────────
DEMO_EVENTS = [
    # patient_001 — PD-L1 updated → should match trial_101, trial_104
    {
        "label": "PD-L1 updated to 65%",
        "event_type": EventType.LAB_RESULT,
        "patient_id": "patient_001",
        "data": {"PD-L1": "65%", "note": "repeat biopsy confirms high PD-L1"},
    },
    # patient_001 — supportive care prescription (safe for IO trials)
    {
        "label": "Dexamethasone 4mg prescribed (supportive care)",
        "event_type": EventType.PRESCRIPTION,
        "patient_id": "patient_001",
        "data": {
            "drug": "dexamethasone",
            "dose": "4mg",
            "route": "oral",
            "indication": "anti-inflammatory supportive care",
            "note": "short course, does not affect immunotherapy eligibility",
        },
    },
    # patient_002 — Stage IV metastases confirmed → should match trial_102, trial_105
    {
        "label": "Stage IV NSCLC with metastases confirmed",
        "event_type": EventType.DIAGNOSIS,
        "patient_id": "patient_002",
        "data": {
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "metastases": "liver and bone",
        },
    },
    # patient_003 — progression post-pembrolizumab confirmed → should match trial_103
    {
        "label": "Progression confirmed after pembrolizumab",
        "event_type": EventType.LAB_RESULT,
        "patient_id": "patient_003",
        "data": {"CEA": "elevated", "CT_scan": "progression"},
    },
    # patient_004 — BRAF V600E reconfirmed → should match trial_201, trial_202, trial_203
    {
        "label": "BRAF V600E reconfirmed, progression on dabrafenib",
        "event_type": EventType.LAB_RESULT,
        "patient_id": "patient_004",
        "data": {"BRAF": "V600E mutation confirmed", "LDH": "normal"},
    },
    # patient_004 — bone protection prescription (safe for melanoma trials)
    {
        "label": "Zoledronic acid 4mg IV prescribed (bone protection)",
        "event_type": EventType.PRESCRIPTION,
        "patient_id": "patient_004",
        "data": {
            "drug": "zoledronic acid",
            "dose": "4mg",
            "route": "IV",
            "indication": "bone metastasis prophylaxis",
            "note": "bisphosphonate; does not affect BRAF/MEK or immunotherapy eligibility",
        },
    },
    # patient_005 — HER2 IHC 3+ and LVEF confirmed → should match trial_301, trial_302
    {
        "label": "HER2 IHC 3+ and LVEF 65% confirmed",
        "event_type": EventType.LAB_RESULT,
        "patient_id": "patient_005",
        "data": {"HER2": "IHC 3+", "LVEF": "65%", "ER": "positive", "PR": "positive"},
    },
    # patient_005 — hormone therapy prescription (safe for HER2-targeted ADC trials)
    {
        "label": "Fulvestrant 500mg prescribed (hormone therapy)",
        "event_type": EventType.PRESCRIPTION,
        "patient_id": "patient_005",
        "data": {
            "drug": "fulvestrant",
            "dose": "500mg",
            "route": "IM",
            "indication": "ER+ hormone receptor suppression",
            "note": "not a HER2-targeted agent; does not affect ADC trial eligibility",
        },
    },
    # patient_006 — newly diagnosed, high PD-L1 → should match trial_101, trial_104
    {
        "label": "Stage IV NSCLC, PD-L1 75%, treatment-naïve",
        "event_type": EventType.DIAGNOSIS,
        "patient_id": "patient_006",
        "data": {
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "PD-L1": "75%",
            "note": "treatment-naïve, biopsy confirmed",
        },
    },
]

# ── Async operations ──────────────────────────────────────────────────────────

async def _connect():
    await mongodb_client.connect()


async def _seed():
    for col in [
        mongodb_client.patients, mongodb_client.trials,
        mongodb_client.events, mongodb_client.trial_matches,
        mongodb_client.agent_memory,
    ]:
        await col.delete_many({})

    patients = get_demo_patients()
    await mongodb_client.patients.insert_many(patients)

    trials = get_demo_trials()
    for trial in trials:
        trial["embedding"] = await vector_service.generate_embedding(
            trial["criteria_text"]
        )
    await mongodb_client.trials.insert_many(trials)

    return len(patients), len(trials)


async def _fetch_patients():
    docs = []
    async for doc in mongodb_client.patients.find(
        {}, {"_id": 1, "age": 1, "diagnosis": 1, "stage": 1,
             "biomarkers": 1, "medications": 1}
    ):
        docs.append(doc)
    return docs


async def _fetch_trials():
    docs = []
    async for doc in mongodb_client.trials.find({}, {"embedding": 0}):
        docs.append(doc)
    return docs


async def _fire_event(evt: dict):
    event = HealthcareEvent(
        event_type=evt["event_type"],
        patient_id=evt["patient_id"],
        data=evt["data"],
        timestamp=datetime.utcnow(),
    )
    result = await mongodb_client.events.insert_one(event.dict())
    matches = await matching_service.process_event(event, result.inserted_id)
    return matches


async def _fetch_matches(patient_id: str):
    return await matching_service.get_patient_matches(patient_id, min_score=0.0)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🏥 Clinical Trial\nMatching")
    st.caption("AI-Powered Demo")
    st.divider()

    # Connection status
    if st.session_state.connected:
        st.success("MongoDB Connected")
    else:
        st.warning("Not Connected")
        if st.button("Connect to MongoDB", use_container_width=True, type="primary"):
            with st.spinner("Connecting…"):
                try:
                    run_async(_connect())
                    st.session_state.connected = True
                    st.rerun()
                except Exception as exc:
                    st.error(f"Connection failed: {exc}")

    if st.session_state.connected:
        st.divider()
        st.write("**Demo Progress**")
        st.write("Data seeded:", "✅" if st.session_state.seeded else "❌")

        n_fired = st.session_state.event_idx
        n_total = len(DEMO_EVENTS)
        st.write(f"Events fired: {n_fired} / {n_total}")
        st.progress(n_fired / n_total)

        if 0 < n_fired < n_total:
            nxt = DEMO_EVENTS[n_fired]
            st.caption(
                f"Next → {nxt['event_type'].value.upper()}  "
                f"({nxt['patient_id']})"
            )
        elif n_fired == n_total:
            st.caption("All events fired ✅")

        st.divider()
        st.caption("Navigate the tabs to explore →")


# ── Main tabs ─────────────────────────────────────────────────────────────────
tab_setup, tab_patients, tab_trials, tab_events, tab_matches = st.tabs(
    ["⚙️ Setup", "👤 Patients", "🧪 Trials", "📡 Events", "🎯 Matches"]
)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB: Setup
# ═══════════════════════════════════════════════════════════════════════════════
with tab_setup:
    st.header("Initialize Demo Data")

    if not st.session_state.connected:
        st.info("Connect to MongoDB using the sidebar to get started.")
    else:
        left, right = st.columns([3, 1], vertical_alignment="center")

        with left:
            st.info(
                "**What gets seeded:**\n"
                "- 4 demo patients (NSCLC ×2, Melanoma, Breast Cancer)\n"
                "- 11 clinical trials across 3 indications\n"
                "- Voyage AI embeddings (1,024-dim) generated for each trial\n\n"
                "⚠️ This clears all existing data in the demo collections."
            )

        with right:
            if st.button("🌱 Seed Demo Data", use_container_width=True, type="primary"):
                with st.spinner("Seeding data — embedding generation takes ~30 s…"):
                    try:
                        n_p, n_t = run_async(_seed())
                        st.session_state.seeded = True
                        st.session_state.event_idx = 0
                        st.session_state.event_log = []
                        st.success(f"✅ {n_p} patients and {n_t} trials loaded.")
                    except Exception as exc:
                        st.error(f"Seeding failed: {exc}")

        if st.session_state.seeded:
            st.success(
                "Demo data is ready. Use the **Patients** and **Trials** tabs "
                "to explore the data, then head to **Events** to run the simulation."
            )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB: Patients
# ═══════════════════════════════════════════════════════════════════════════════
with tab_patients:
    st.header("Demo Patients")

    if not st.session_state.seeded:
        st.info("Seed demo data first (Setup tab).")
    else:
        patients = run_async(_fetch_patients())

        _icons = {
            "lung": "🫁",
            "melanoma": "🔬",
            "breast": "🩺",
        }

        # 2-column card grid
        for row_start in range(0, len(patients), 2):
            cols = st.columns(2)
            for col_i, col in enumerate(cols):
                idx = row_start + col_i
                if idx >= len(patients):
                    break
                p = patients[idx]
                diag = p.get("diagnosis", "").lower()
                icon = next((v for k, v in _icons.items() if k in diag), "🏥")

                with col:
                    with st.container(border=True):
                        st.subheader(f"{icon} {p['_id']}")

                        m1, m2, m3 = st.columns(3)
                        m1.metric("Age", p.get("age", "—"))
                        m2.metric("Stage", p.get("stage", "—"))
                        m3.metric("Type", diag.split()[-1].title() if diag else "—")

                        bm = p.get("biomarkers", {})
                        if bm:
                            st.write("**Biomarkers**")
                            st.write("  ·  ".join(f"`{k}: {v}`" for k, v in bm.items()))

                        meds = p.get("medications", [])
                        if meds:
                            st.write("**Medications**")
                            st.write(", ".join(meds))


# ═══════════════════════════════════════════════════════════════════════════════
# TAB: Trials
# ═══════════════════════════════════════════════════════════════════════════════
with tab_trials:
    st.header("Clinical Trials")

    if not st.session_state.seeded:
        st.info("Seed demo data first (Setup tab).")
    else:
        trials = run_async(_fetch_trials())

        _phase_color = {"I": "🔵", "II": "🟡", "III": "🟢", "I/II": "🟣"}

        for trial in trials:
            phase = trial.get("phase", "?")
            phase_icon = _phase_color.get(phase, "⚪")
            label = (
                f"{phase_icon} **{trial['_id']}** — {trial.get('title', 'Untitled')}  "
                f"`Phase {phase}` · {trial.get('condition', '').title()}"
            )
            with st.expander(label):
                c1, c2, c3 = st.columns(3)
                c1.write(f"**Condition:** {trial.get('condition', '—').title()}")
                c2.write(f"**Intervention:** {trial.get('intervention', '—')}")
                c3.write(f"**Sponsor:** {trial.get('sponsor', '—')}")

                inc_col, exc_col = st.columns(2)
                with inc_col:
                    st.write("**Inclusion Criteria**")
                    for crit in trial.get("inclusion_criteria", []):
                        st.write(f"✅ {crit}")
                with exc_col:
                    st.write("**Exclusion Criteria**")
                    for crit in trial.get("exclusion_criteria", []):
                        st.write(f"❌ {crit}")

                bm_req = trial.get("biomarker_requirements", {})
                if bm_req:
                    st.write("**Required Biomarkers**")
                    st.write("  ·  ".join(f"`{k}: {v}`" for k, v in bm_req.items()))


# ═══════════════════════════════════════════════════════════════════════════════
# TAB: Events
# ═══════════════════════════════════════════════════════════════════════════════
with tab_events:
    st.header("Healthcare Event Simulation")
    st.write(
        "Fire events one at a time or all at once. Each event triggers the full "
        "LangGraph matching pipeline (vector search → pre-filter → LLM reasoning)."
    )

    if not st.session_state.seeded:
        st.info("Seed demo data first (Setup tab).")
    else:
        # ── Event queue table ─────────────────────────────────────────────────
        st.subheader("Event Queue")

        header = st.columns([0.5, 1.5, 2.5, 1.5, 1])
        for h, label in zip(header, ["#", "Type", "Description", "Patient", "Status"]):
            h.write(f"**{label}**")
        st.divider()

        for i, evt in enumerate(DEMO_EVENTS):
            fired = i < st.session_state.event_idx
            is_next = i == st.session_state.event_idx
            status = "✅ Fired" if fired else ("▶️ **Next**" if is_next else "⏳ Pending")

            cols = st.columns([0.5, 1.5, 2.5, 1.5, 1])
            cols[0].write(f"**{i + 1}**")
            cols[1].write(f"`{evt['event_type'].value.upper()}`")
            cols[2].write(evt["label"])
            cols[3].write(evt["patient_id"])
            cols[4].write(status)

        st.divider()

        # ── Fire buttons ──────────────────────────────────────────────────────
        remaining = st.session_state.event_idx < len(DEMO_EVENTS)

        btn_col1, btn_col2, _ = st.columns([1, 1, 2])
        fire_next = btn_col1.button(
            "▶️ Fire Next Event",
            use_container_width=True,
            type="primary",
            disabled=not remaining,
        )
        fire_all = btn_col2.button(
            "⏩ Fire All Remaining",
            use_container_width=True,
            disabled=not remaining,
        )

        events_to_fire = []
        if fire_next and remaining:
            events_to_fire = [DEMO_EVENTS[st.session_state.event_idx]]
        elif fire_all and remaining:
            events_to_fire = DEMO_EVENTS[st.session_state.event_idx:]

        for evt in events_to_fire:
            idx = st.session_state.event_idx
            label = f"Event {idx + 1}/{len(DEMO_EVENTS)}: {evt['label']} → {evt['patient_id']}"
            with st.spinner(f"Processing {label}…"):
                try:
                    matches = run_async(_fire_event(evt))
                    eligible = [m for m in matches if m.status == "eligible"]
                    st.session_state.event_log.append({
                        "num": idx + 1,
                        "type": evt["event_type"].value.upper(),
                        "patient": evt["patient_id"],
                        "label": evt["label"],
                        "n_matches": len(matches),
                        "n_eligible": len(eligible),
                        "ts": datetime.now().strftime("%H:%M:%S"),
                    })
                    st.session_state.event_idx += 1
                except Exception as exc:
                    st.error(f"Processing failed for event {idx + 1}: {exc}")
                    break

        if events_to_fire:
            st.rerun()

        # ── Event log ─────────────────────────────────────────────────────────
        if st.session_state.event_log:
            st.subheader("Processing Log")
            for entry in reversed(st.session_state.event_log):
                eligible_text = (
                    f"🟢 {entry['n_eligible']} eligible"
                    if entry["n_eligible"] > 0
                    else "🔴 none eligible"
                )
                st.success(
                    f"[{entry['ts']}] **Event #{entry['num']}** — "
                    f"`{entry['type']}` for `{entry['patient']}` — "
                    f"*{entry['label']}* — "
                    f"{entry['n_matches']} matches, {eligible_text}"
                )

            if not remaining:
                st.balloons()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB: Matches
# ═══════════════════════════════════════════════════════════════════════════════
with tab_matches:
    st.header("Trial Match Results")

    if not st.session_state.seeded or st.session_state.event_idx == 0:
        st.info("Fire at least one event (Events tab) to populate match results.")
    else:
        # Patients that have had at least one event fired
        active_patients = sorted(
            set(DEMO_EVENTS[i]["patient_id"] for i in range(st.session_state.event_idx))
        )

        selected_patient = st.selectbox("Select patient", active_patients)

        with st.spinner(f"Loading matches for {selected_patient}…"):
            try:
                matches = run_async(_fetch_matches(selected_patient))
            except Exception as exc:
                st.error(f"Failed to load matches: {exc}")
                matches = []

        if not matches:
            st.info("No matches stored yet for this patient.")
        else:
            # ── Summary metrics ───────────────────────────────────────────────
            n_eligible = sum(1 for m in matches if m.get("status") == "eligible")
            avg_score = (
                sum(m.get("score", 0) for m in matches) / len(matches)
                if matches else 0
            )
            best_score = max((m.get("score", 0) for m in matches), default=0)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Matches", len(matches))
            c2.metric("Eligible", n_eligible)
            c3.metric("Avg Score", f"{avg_score:.3f}")
            c4.metric("Best Score", f"{best_score:.3f}")

            st.divider()

            # ── Match cards (sorted best-first) ──────────────────────────────
            for match in sorted(matches, key=lambda m: m.get("score", 0), reverse=True):
                status = match.get("status", "unknown")
                score = match.get("score", 0.0)
                is_eligible = status == "eligible"

                with st.container(border=True):
                    h1, h2, h3 = st.columns([4, 1, 1])

                    with h1:
                        icon = "🟢" if is_eligible else "🔴"
                        trial_title = match.get("trial_title", "") or match.get("trial_id", "")
                        st.write(
                            f"**{icon} {match.get('trial_id', '?')}** "
                            f"— {trial_title[:70]}"
                        )

                    with h2:
                        if is_eligible:
                            st.success("Eligible")
                        else:
                            st.error("Excluded")

                    with h3:
                        st.metric("Score", f"{score:.3f}")

                    st.progress(min(score, 1.0))

                    with st.expander("View details"):
                        explanation = match.get("explanation", "")
                        if explanation:
                            st.write("**AI Explanation**")
                            st.write(explanation)

                        d1, d2 = st.columns(2)

                        with d1:
                            inc_met = match.get("inclusion_met", [])
                            if inc_met:
                                st.write("**Inclusion criteria met**")
                                for c in inc_met:
                                    st.write(f"✅ {c}")

                        with d2:
                            exc_viol = match.get("exclusion_violated", [])
                            if exc_viol:
                                st.write("**Exclusion criteria violated**")
                                for c in exc_viol:
                                    st.write(f"❌ {c}")

                        vec_score = match.get("vector_score")
                        confidence = match.get("confidence")
                        if vec_score is not None or confidence is not None:
                            st.divider()
                            s1, s2 = st.columns(2)
                            if vec_score is not None:
                                s1.metric("Vector Similarity", f"{vec_score:.3f}")
                            if confidence is not None:
                                s2.metric("LLM Confidence", f"{confidence:.3f}")
