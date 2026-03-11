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
    """Get demo event sequence"""
    return [
        {
            "event_type": EventType.PRESCRIPTION,
            "patient_id": "patient_002",
            "data": {
                "drug": "nivolumab",
                "dose": "240mg",
                "frequency": "every 2 weeks"
            },
            "description": "Prescription: nivolumab for advanced NSCLC"
        },
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_001",
            "data": {
                "PD-L1": "60%",
                "test_date": "2024-01-15"
            },
            "description": "Lab result: PD-L1 = 60%"
        },
        {
            "event_type": EventType.PRESCRIPTION,
            "patient_id": "patient_001",
            "data": {
                "drug": "pembrolizumab",
                "dose": "200mg",
                "frequency": "every 3 weeks"
            },
            "description": "Prescription: pembrolizumab"
        },
        {
            "event_type": EventType.LAB_RESULT,
            "patient_id": "patient_002",
            "data": {
                "PD-L1": "25%",
                "EGFR": "negative",
                "test_date": "2024-01-16"
            },
            "description": "Lab result: PD-L1 = 25%, EGFR negative"
        },
        {
            "event_type": EventType.DIAGNOSIS,
            "patient_id": "patient_003",
            "data": {
                "diagnosis": "melanoma",
                "stage": "IV",
                "progression": "true"
            },
            "description": "Diagnosis update: melanoma stage IV progression"
        }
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

    patients = ["patient_001", "patient_002", "patient_003"]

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

