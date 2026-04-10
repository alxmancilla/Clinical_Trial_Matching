"""
Event simulation script for demo
"""
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

from app.db.models import HealthcareEvent, EventType
from app.db.mongo_client import mongodb_client
from app.services.matching_service import matching_service

console = Console()


def get_demo_events() -> List[Dict[str, Any]]:
    """
    Get demo event sequence.

    Events update biomarker values / confirm diagnoses so that each firing
    triggers the matching pipeline for a patient who is eligible for one or
    more trials.  No event adds a drug that is itself an exclusion criterion.
    """
    return [
        # patient_001: PD-L1 updated → confirms eligibility for trial_101, trial_104
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_001",
            "data": {
                "PD-L1": "65%",
                "note": "repeat biopsy confirms high PD-L1 expression"
            },
            "description": "Lab: PD-L1 updated to 65% for patient_001"
        },
        # patient_001: supportive care prescription — safe for IO trials
        {
            "event_type": EventType.PRESCRIPTION,
            "patient_id": "patient_001",
            "data": {
                "drug": "dexamethasone",
                "dose": "4mg",
                "route": "oral",
                "indication": "anti-inflammatory supportive care",
                "note": "short course; does not affect immunotherapy eligibility"
            },
            "description": "Prescription: dexamethasone 4mg (supportive care) for patient_001"
        },
        # patient_002: metastases confirmed → confirms eligibility for trial_102, trial_105
        {
            "event_type": EventType.DIAGNOSIS,
            "patient_id": "patient_002",
            "data": {
                "diagnosis": "non-small cell lung cancer",
                "stage": "IV",
                "metastases": "liver and bone",
                "note": "staging workup confirms Stage IV with distant metastases"
            },
            "description": "Diagnosis: Stage IV NSCLC with metastases confirmed for patient_002"
        },
        # patient_003: progression documented → confirms eligibility for trial_103
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_003",
            "data": {
                "CEA": "elevated",
                "CT_scan": "progression",
                "note": "radiographic progression confirmed after pembrolizumab regimen"
            },
            "description": "Lab: disease progression confirmed post-pembrolizumab for patient_003"
        },
        # patient_004: BRAF V600E reconfirmed → triggers melanoma trial matching
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_004",
            "data": {
                "BRAF": "V600E mutation confirmed",
                "LDH": "normal",
                "note": "molecular re-testing confirms BRAF V600E; progression on dabrafenib"
            },
            "description": "Lab: BRAF V600E reconfirmed, progression on dabrafenib for patient_004"
        },
        # patient_004: bone protection prescription — safe for melanoma trials
        {
            "event_type": EventType.PRESCRIPTION,
            "patient_id": "patient_004",
            "data": {
                "drug": "zoledronic acid",
                "dose": "4mg",
                "route": "IV",
                "indication": "bone metastasis prophylaxis",
                "note": "bisphosphonate; does not affect BRAF/MEK or immunotherapy eligibility"
            },
            "description": "Prescription: zoledronic acid 4mg IV (bone protection) for patient_004"
        },
        # patient_005: HER2 and cardiac function confirmed → triggers breast cancer trial matching
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_005",
            "data": {
                "HER2": "IHC 3+",
                "LVEF": "65%",
                "ER": "positive",
                "PR": "positive",
                "note": "cardiac workup and receptor status confirmed prior to next-line therapy"
            },
            "description": "Lab: HER2 IHC 3+, LVEF 65% confirmed for patient_005"
        },
        # patient_005: hormone therapy prescription — safe for HER2-targeted ADC trials
        {
            "event_type": EventType.PRESCRIPTION,
            "patient_id": "patient_005",
            "data": {
                "drug": "fulvestrant",
                "dose": "500mg",
                "route": "IM",
                "indication": "ER+ hormone receptor suppression",
                "note": "not a HER2-targeted agent; does not affect ADC trial eligibility"
            },
            "description": "Prescription: fulvestrant 500mg IM (hormone therapy) for patient_005"
        },
        # patient_006: high PD-L1 newly diagnosed → triggers NSCLC first-line matching
        {
            "event_type": EventType.DIAGNOSIS,
            "patient_id": "patient_006",
            "data": {
                "diagnosis": "non-small cell lung cancer",
                "stage": "IV",
                "PD-L1": "75%",
                "note": "biopsy confirms Stage IV NSCLC with high PD-L1; treatment-naïve"
            },
            "description": "Diagnosis: Stage IV NSCLC, PD-L1 75%, treatment-naïve (patient_006)"
        },
    ]


async def simulate_event_stream():
    """Simulate streaming events"""
    console.print("\n[bold cyan]Starting Event Stream Simulation[/bold cyan]\n")
    
    events = get_demo_events()
    
    for i, event_data in enumerate(events, 1):
        console.print(f"\n[bold yellow]Event {i}/{len(events)}[/bold yellow]")
        console.print(Panel(
            f"[green]Type:[/green] {event_data['event_type']}\n"
            f"[green]Patient:[/green] {event_data['patient_id']}\n"
            f"[green]Description:[/green] {event_data['description']}",
            title="Incoming Event",
            border_style="blue"
        ))
        
        # Create event
        event = HealthcareEvent(
            event_type=event_data["event_type"],
            patient_id=event_data["patient_id"],
            data=event_data["data"],
            timestamp=datetime.utcnow()
        )
        
        # Insert to database
        await mongodb_client.events.insert_one(event.dict())
        
        console.print("[cyan]→ Updating patient profile...[/cyan]")
        await asyncio.sleep(0.5)
        
        console.print("[cyan]→ Re-evaluating clinical trials...[/cyan]")
        await asyncio.sleep(0.5)
        
        # Process event
        matches = await matching_service.process_event(event)
        
        # Display results
        if matches:
            console.print(f"\n[bold green]Found {len(matches)} trial matches:[/bold green]\n")
            
            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Trial ID", style="cyan")
            table.add_column("Status", style="yellow")
            table.add_column("Score", justify="right", style="green")
            table.add_column("Explanation", style="white")
            
            for match in matches[:3]:  # Show top 3
                status_color = "green" if match.status == "eligible" else "red"
                table.add_row(
                    match.trial_id,
                    f"[{status_color}]{match.status}[/{status_color}]",
                    f"{match.score:.2f}",
                    match.explanation[:80] + "..." if len(match.explanation) > 80 else match.explanation
                )
            
            console.print(table)
        else:
            console.print("[yellow]No matches found[/yellow]")
        
        # Wait before next event
        if i < len(events):
            console.print("\n[dim]Waiting for next event...[/dim]")
            await asyncio.sleep(2)
    
    console.print("\n[bold green]✓ Event stream simulation completed[/bold green]\n")


async def display_final_summary():
    """Display final summary of all matches"""
    console.print("\n[bold cyan]Final Summary - All Patient Matches[/bold cyan]\n")

    patients = ["patient_001", "patient_002", "patient_003",
                "patient_004", "patient_005", "patient_006"]

    for patient_id in patients:
        # Lower threshold to show all matches, including excluded ones
        matches = await matching_service.get_patient_matches(patient_id, min_score=0.0)
        
        if matches:
            console.print(f"\n[bold]{patient_id}[/bold]: {len(matches)} matches")

            for match in matches:  # Show all matches
                console.print(
                    f"  • {match['trial_id']}: "
                    f"[{'green' if match['status'] == 'eligible' else 'red'}]"
                    f"{match['status']}[/] "
                    f"(score: {match['score']:.2f})"
                )
        else:
            console.print(f"\n[bold]{patient_id}[/bold]: No matches")


if __name__ == "__main__":
    async def main():
        await mongodb_client.connect()
        await simulate_event_stream()
        await display_final_summary()
        await mongodb_client.disconnect()
    
    asyncio.run(main())

