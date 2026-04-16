"""
Medical Ontology Service for Clinical Trial Matching

Provides semantic expansion of medical terms using a curated ontology.
This improves match quality by understanding:
- Disease synonyms and hierarchies
- Drug classes and mechanisms
- Biomarker relationships
"""

import json
from pathlib import Path
from typing import Set, Dict, List, Optional
import structlog

logger = structlog.get_logger()


class ClinicalOntologyService:
    """
    Lightweight ontology service using curated JSON knowledge base
    
    Provides semantic expansion for:
    - Diseases (synonyms, subtypes, parent terms)
    - Drugs (brand names, drug classes, mechanisms)
    - Biomarkers (aliases, mutations, pathways)
    """
    
    def __init__(self, ontology_path: Optional[Path] = None):
        """
        Initialize ontology service
        
        Args:
            ontology_path: Path to ontology JSON file (defaults to bundled ontology)
        """
        if ontology_path is None:
            ontology_path = Path(__file__).parent.parent.parent / "data" / "ontologies" / "clinical_trial_ontology.json"
        
        self.ontology_path = ontology_path
        self.ontology = self._load_ontology()
        
        logger.info(
            "Ontology service initialized",
            diseases=len(self.ontology.get("diseases", {})),
            drugs=len(self.ontology.get("drugs", {})),
            biomarkers=len(self.ontology.get("biomarkers", {}))
        )
    
    def _load_ontology(self) -> Dict:
        """Load ontology from JSON file"""
        try:
            with open(self.ontology_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Ontology file not found: {self.ontology_path}, using empty ontology")
            return {"diseases": {}, "drugs": {}, "biomarkers": {}, "relationships": {}}
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse ontology JSON: {e}")
            return {"diseases": {}, "drugs": {}, "biomarkers": {}, "relationships": {}}
    
    def expand_diagnosis(self, diagnosis: str) -> Set[str]:
        """
        Expand diagnosis with synonyms, subtypes, and related terms
        
        Args:
            diagnosis: Disease name (e.g., "NSCLC", "melanoma")
            
        Returns:
            Set of expanded terms including synonyms and subtypes
            
        Example:
            >>> expand_diagnosis("NSCLC")
            {"NSCLC", "non-small cell lung cancer", "lung cancer", 
             "lung adenocarcinoma", "advanced NSCLC", ...}
        """
        terms = {diagnosis}
        
        diagnosis_lower = diagnosis.lower()
        
        # Search for matching disease
        for disease_key, disease_data in self.ontology.get("diseases", {}).items():
            # Check if diagnosis matches key or canonical name
            if (disease_key.lower() in diagnosis_lower or 
                diagnosis_lower in disease_data.get("canonical_name", "").lower()):
                
                # Add canonical name
                terms.add(disease_data["canonical_name"])
                
                # Add all synonyms
                terms.update(disease_data.get("synonyms", []))
                
                # Add subtypes (more specific conditions)
                terms.update(disease_data.get("subtypes", []))
                
                # Add stage variants
                terms.update(disease_data.get("stage_variants", []))
                
                logger.debug(
                    "Expanded diagnosis",
                    original=diagnosis,
                    expanded_count=len(terms)
                )
                break
        
        return terms
    
    def expand_medication(self, medication: str) -> Set[str]:
        """
        Expand medication with brand names, drug classes, and mechanisms
        
        Args:
            medication: Drug name (e.g., "pembrolizumab", "Keytruda")
            
        Returns:
            Set of expanded terms including brand names and drug classes
            
        Example:
            >>> expand_medication("pembrolizumab")
            {"pembrolizumab", "Keytruda", "checkpoint inhibitor", 
             "PD-1 inhibitor", "immunotherapy", ...}
        """
        terms = {medication}
        
        med_lower = medication.lower()
        
        # Search for matching drug
        for drug_key, drug_data in self.ontology.get("drugs", {}).items():
            # Check if medication matches key, canonical name, or brand name
            brand_names_lower = [b.lower() for b in drug_data.get("brand_names", [])]
            
            if (med_lower == drug_key.lower() or 
                med_lower == drug_data.get("canonical_name", "").lower() or
                med_lower in brand_names_lower):
                
                # Add canonical name
                terms.add(drug_data["canonical_name"])
                
                # Add brand names
                terms.update(drug_data.get("brand_names", []))
                
                # Add drug classes (very important for matching!)
                terms.update(drug_data.get("drug_class", []))
                
                # Add mechanism of action
                if "mechanism" in drug_data:
                    terms.add(drug_data["mechanism"])
                
                # Add targets
                terms.update(drug_data.get("targets", []))

                logger.debug(
                    "Expanded medication",
                    original=medication,
                    expanded_count=len(terms)
                )
                break

        return terms

    def expand_biomarker(self, biomarker: str) -> Set[str]:
        """
        Expand biomarker with aliases and related terms

        Args:
            biomarker: Biomarker name (e.g., "PD-L1", "EGFR", "HER2")

        Returns:
            Set of expanded terms including aliases and gene names

        Example:
            >>> expand_biomarker("PD-L1")
            {"PD-L1", "PDL1", "CD274", "B7-H1", "programmed death-ligand 1"}
        """
        terms = {biomarker}

        biomarker_upper = biomarker.upper().replace("-", "").replace(" ", "")

        # Search for matching biomarker
        for bio_key, bio_data in self.ontology.get("biomarkers", {}).items():
            bio_key_normalized = bio_key.upper().replace("-", "").replace(" ", "")

            if biomarker_upper == bio_key_normalized:
                # Add canonical name
                terms.add(bio_data["canonical_name"])

                # Add all aliases
                terms.update(bio_data.get("aliases", []))

                # Add gene name
                if "gene" in bio_data:
                    terms.add(bio_data["gene"])

                # Add specific mutations if present in original biomarker string
                if "mutations" in bio_data:
                    for mutation in bio_data["mutations"]:
                        if mutation.lower() in biomarker.lower():
                            terms.add(f"{bio_key} {mutation}")
                            terms.add(mutation)

                logger.debug(
                    "Expanded biomarker",
                    original=biomarker,
                    expanded_count=len(terms)
                )
                break

        return terms

    def get_predictive_biomarkers(self, drug: str) -> List[str]:
        """
        Find biomarkers that predict response to a specific drug

        Args:
            drug: Drug name

        Returns:
            List of biomarkers predictive of drug response

        Example:
            >>> get_predictive_biomarkers("pembrolizumab")
            ["PD-L1"]
        """
        biomarkers = []

        drug_lower = drug.lower()

        for bio_key, bio_data in self.ontology.get("biomarkers", {}).items():
            predictive_drugs = [d.lower() for d in bio_data.get("predictive_for", [])]
            if drug_lower in predictive_drugs:
                biomarkers.append(bio_key)

        return biomarkers

    def get_drug_indications(self, drug: str, biomarker: Optional[str] = None) -> List[Dict]:
        """
        Get conditions that a drug treats, optionally filtered by biomarker

        Args:
            drug: Drug name
            biomarker: Optional biomarker to filter indications

        Returns:
            List of indication dictionaries with condition, biomarker requirements, etc.
        """
        indications = []

        drug_lower = drug.lower()

        for relationship in self.ontology.get("relationships", {}).get("drug_treats_condition", []):
            if relationship["drug"].lower() == drug_lower:
                if biomarker is None or biomarker.upper() in relationship.get("biomarker_requirement", "").upper():
                    indications.append(relationship)

        return indications

    def expand_patient_profile(self, diagnosis: str, medications: List[str], biomarkers: Dict[str, str]) -> Set[str]:
        """
        Comprehensive expansion of entire patient profile

        Args:
            diagnosis: Patient diagnosis
            medications: List of current medications
            biomarkers: Dictionary of biomarker: value pairs

        Returns:
            Set of all expanded terms for the patient

        Example:
            >>> expand_patient_profile(
            ...     "NSCLC",
            ...     ["pembrolizumab"],
            ...     {"PD-L1": "60%"}
            ... )
            {"NSCLC", "lung cancer", "pembrolizumab", "Keytruda",
             "checkpoint inhibitor", "PD-L1", "PDL1", ...}
        """
        all_terms = set()

        # Expand diagnosis
        all_terms.update(self.expand_diagnosis(diagnosis))

        # Expand all medications
        for medication in medications:
            all_terms.update(self.expand_medication(medication))

        # Expand all biomarkers
        for biomarker, value in biomarkers.items():
            all_terms.update(self.expand_biomarker(biomarker))
            # Include the biomarker with its value
            all_terms.add(f"{biomarker} {value}")

        logger.info(
            "Expanded patient profile",
            original_terms=1 + len(medications) + len(biomarkers),
            expanded_terms=len(all_terms)
        )

        return all_terms

    def get_ontology_stats(self) -> Dict[str, int]:
        """Get statistics about the loaded ontology"""
        return {
            "diseases": len(self.ontology.get("diseases", {})),
            "drugs": len(self.ontology.get("drugs", {})),
            "biomarkers": len(self.ontology.get("biomarkers", {})),
            "drug_condition_relationships": len(
                self.ontology.get("relationships", {}).get("drug_treats_condition", [])
            ),
            "biomarker_drug_relationships": len(
                self.ontology.get("relationships", {}).get("biomarker_predicts_response", [])
            )
        }


# Global singleton instance
ontology_service = ClinicalOntologyService()
