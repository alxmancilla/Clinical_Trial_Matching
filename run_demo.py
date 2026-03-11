#!/usr/bin/env python3
"""
Clinical Trial Matching Platform - Demo Runner

This script demonstrates the complete event-driven matching pipeline:
1. Seeds demo patients and trials
2. Simulates healthcare events
3. Shows real-time trial matching results
"""
import asyncio
import sys
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from app.db.mongo_client import mongodb_client
from app.data.seed_patients import get_demo_patients
from app.data.seed_trials import get_demo_trials
from app.services.vector_service import vector_service
from app.scripts.simulate_events import simulate_event_stream, display_final_summary

console = Console()


async def setup_database():
    """Setup database with demo data"""
    console.print("\n[bold cyan]Setting up database...[/bold cyan]\n")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        # Connect to MongoDB
        task = progress.add_task("Connecting to MongoDB...", total=None)
        await mongodb_client.connect()
        progress.update(task, completed=True)
        
        # Clear existing data
        task = progress.add_task("Clearing existing data...", total=None)
        await mongodb_client.patients.delete_many({})
        await mongodb_client.trials.delete_many({})
        await mongodb_client.events.delete_many({})
        await mongodb_client.trial_matches.delete_many({})
        await mongodb_client.agent_memory.delete_many({})
        progress.update(task, completed=True)
        
        # Insert patients
        task = progress.add_task("Inserting demo patients...", total=None)
        patients = get_demo_patients()
        await mongodb_client.patients.insert_many(patients)
        progress.update(task, completed=True)
        console.print(f"  ✓ Inserted {len(patients)} patients")
        
        # Insert trials with embeddings
        task = progress.add_task("Inserting demo trials (generating embeddings)...", total=None)
        trials = get_demo_trials()
        
        for trial in trials:
            # Generate embedding
            embedding = await vector_service.generate_embedding(trial["criteria_text"])
            trial["embedding"] = embedding
        
        await mongodb_client.trials.insert_many(trials)
        progress.update(task, completed=True)
        console.print(f"  ✓ Inserted {len(trials)} trials with embeddings")
    
    console.print("\n[bold green]✓ Database setup complete[/bold green]\n")


async def run_demo():
    """Run the complete demo"""
    console.print(Panel.fit(
        "[bold cyan]Real-Time AI Clinical Trial Matching Platform[/bold cyan]\n"
        "[yellow]Event-Driven Streaming Architecture Demo[/yellow]",
        border_style="blue"
    ))
    
    try:
        # Setup database
        await setup_database()
        
        # Display info
        console.print(Panel(
            "[bold]Demo Scenario:[/bold]\n\n"
            "1. Patients exist in the system\n"
            "2. Clinical trials are loaded with vector embeddings\n"
            "3. Healthcare events arrive (prescriptions, lab results, etc.)\n"
            "4. Atlas Stream Processing updates patient records\n"
            "5. LangGraph agents evaluate eligibility\n"
            "6. Vector search retrieves relevant trials\n"
            "7. System updates trial matches in real-time\n\n"
            "[dim]Watch as events trigger the matching pipeline...[/dim]",
            title="How It Works",
            border_style="green"
        ))
        
        input("\nPress Enter to start event simulation...")
        
        # Simulate events
        await simulate_event_stream()
        
        # Display summary
        await display_final_summary()
        
        console.print("\n[bold green]✓ Demo completed successfully![/bold green]\n")
        
        console.print(Panel(
            "[bold]Next Steps:[/bold]\n\n"
            "• Start the API server: [cyan]python -m app.main[/cyan]\n"
            "• View API docs: [cyan]http://localhost:8000/docs[/cyan]\n"
            "• Create events via API: [cyan]POST /api/v1/events[/cyan]\n"
            "• Get patient matches: [cyan]GET /api/v1/matches/{patient_id}[/cyan]\n\n"
            "[dim]The event processor will continue to monitor for new events.[/dim]",
            title="API Usage",
            border_style="blue"
        ))
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Demo interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"\n[bold red]Error: {str(e)}[/bold red]")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(run_demo())
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting...[/yellow]")
        sys.exit(0)

