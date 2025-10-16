# FINDDR Modular Execution Scripts

This directory contains modular scripts that break down the end-to-end pipeline into smaller, testable chunks.

## 📁 Directory Structure

```
scripts/
├── README.md                          # This file
├── 00_setup_verify.sh                 # Environment setup and verification
├── 01_setup_neo4j.sh                  # Neo4j setup and configuration
├── 02_install_dependencies.sh         # Install all dependencies
├── 03_verify_data.sh                  # Verify input data files
├── 10_run_graphrag_ingestion.sh       # Graph-RAG data ingestion (Steps 1-2)
├── 11_run_graphrag_extraction.sh      # Entity & relationship extraction (Steps 3-4)
├── 12_run_graphrag_construction.sh    # Graph construction & Neo4j (Step 5)
├── 13_run_graphrag_indexing.sh        # Vector indexing (Step 6)
├── 14_test_graphrag_retrieval.sh      # Test retrieval (Steps 7-10)
├── 20_initialize_rag_interfaces.sh    # Initialize FINDDR RAG interfaces
├── 21_generate_section_1.sh           # Generate Company Overview
├── 22_generate_section_2.sh           # Generate Financial Performance
├── 23_generate_section_3.sh           # Generate Business Analysis
├── 24_generate_section_4.sh           # Generate Risk Factors
├── 25_generate_section_5.sh           # Generate Corporate Governance
├── 26_generate_section_6.sh           # Generate Future Outlook
├── 27_assemble_final_report.sh        # Assemble complete report
├── 30_verify_outputs.sh               # Verify all outputs
├── 31_generate_diagrams.sh            # Generate visualization diagrams
├── 99_cleanup.sh                      # Cleanup temporary files
└── helpers/
    ├── common.sh                      # Common functions and variables
    └── logging.sh                     # Logging utilities
```

## 🎯 Usage Patterns

### Pattern 1: Sequential Execution (Recommended for First Run)

Run all scripts in order:

```bash
cd /Users/arnabkar101/Documents/development/finddr-dev/finddr_report/scripts

# Phase 0: Setup
./00_setup_verify.sh
./01_setup_neo4j.sh
./02_install_dependencies.sh
./03_verify_data.sh

# Phase 1: Graph-RAG Pipeline
./10_run_graphrag_ingestion.sh
./11_run_graphrag_extraction.sh
./12_run_graphrag_construction.sh
./13_run_graphrag_indexing.sh
./14_test_graphrag_retrieval.sh

# Phase 2: FINDDR Report Generation
./20_initialize_rag_interfaces.sh
./21_generate_section_1.sh
./22_generate_section_2.sh
./23_generate_section_3.sh
./24_generate_section_4.sh
./25_generate_section_5.sh
./26_generate_section_6.sh
./27_assemble_final_report.sh

# Phase 3: Verification & Visualization
./30_verify_outputs.sh
./31_generate_diagrams.sh
```

### Pattern 2: Selective Testing

Test specific components:

```bash
# Only test Graph-RAG extraction
./11_run_graphrag_extraction.sh

# Only generate one section
./21_generate_section_1.sh

# Only verify outputs
./30_verify_outputs.sh
```

### Pattern 3: Resume from Checkpoint

If a script fails, fix the issue and resume:

```bash
# If extraction failed, rerun from extraction onwards
./11_run_graphrag_extraction.sh
./12_run_graphrag_construction.sh
# ... continue
```

### Pattern 4: Development/Testing

Test individual components during development:

```bash
# Test RAG interface initialization
./20_initialize_rag_interfaces.sh

# Test specific section generation
./21_generate_section_1.sh

# Verify everything works
./30_verify_outputs.sh
```

## 📋 Script Descriptions

### Setup Scripts (00-03)

#### `00_setup_verify.sh`
**Purpose**: Verify environment prerequisites
**Checks**:
- Python 3.8+
- Virtual environment
- Docker
- Required directories
- File permissions

**Output**: ✓/✗ for each requirement

#### `01_setup_neo4j.sh`
**Purpose**: Setup and start Neo4j database
**Actions**:
- Pull Neo4j Docker image
- Create and start container
- Configure authentication
- Wait for startup
- Verify connectivity

**Output**: Neo4j running on localhost:7687

#### `02_install_dependencies.sh`
**Purpose**: Install all Python dependencies
**Actions**:
- Install Graph-RAG requirements
- Install FINDDR package
- Verify installations

**Output**: All packages installed

#### `03_verify_data.sh`
**Purpose**: Verify input data files exist and are valid
**Checks**:
- CSV file structure
- File sizes
- Column headers
- Data integrity

**Output**: Data validation report

### Graph-RAG Scripts (10-14)

#### `10_run_graphrag_ingestion.sh`
**Purpose**: Steps 1-2 of Graph-RAG pipeline
**Actions**:
- Load CSV files
- Create row-based chunks
- Save intermediate results

**Output**: `context/Graph-RAG/temp/chunks.json`

#### `11_run_graphrag_extraction.sh`
**Purpose**: Steps 3-4 of Graph-RAG pipeline
**Actions**:
- Extract entities from chunks
- Extract relationships
- Deduplicate results
- Save entity and relationship files

**Output**:
- `output/extracted_entities.json`
- `output/extracted_relationships.json`

#### `12_run_graphrag_construction.sh`
**Purpose**: Step 5 of Graph-RAG pipeline
**Actions**:
- Build NetworkX graph
- Persist to Neo4j
- Create indexes
- Generate statistics

**Output**:
- Neo4j database populated
- `output/graph_statistics.json`

#### `13_run_graphrag_indexing.sh`
**Purpose**: Step 6 of Graph-RAG pipeline
**Actions**:
- Generate embeddings
- Create FAISS indexes
- Save vector stores

**Output**:
- `output/vector_store/nodes.faiss`
- `output/vector_store/edges.faiss`
- `output/indexing_stats.json`

#### `14_test_graphrag_retrieval.sh`
**Purpose**: Test Steps 7-10 (retrieval system)
**Actions**:
- Test vector queries
- Test graph queries
- Test hybrid queries
- Test adaptive queries

**Output**: Test results with sample queries

### FINDDR Scripts (20-27)

#### `20_initialize_rag_interfaces.sh`
**Purpose**: Initialize RAG interfaces from Graph-RAG
**Actions**:
- Create factory configuration
- Initialize adapters
- Verify connections

**Output**: RAG interfaces ready

#### `21_generate_section_1.sh`
**Purpose**: Generate Company Overview section
**Strategy**: Hybrid (60% Vector + 40% Graph)
**Output**: `output/sections/section_1_company_overview.json`

#### `22_generate_section_2.sh`
**Purpose**: Generate Financial Performance section
**Strategy**: Vector-only (90%)
**Output**: `output/sections/section_2_financial_performance.json`

#### `23_generate_section_3.sh`
**Purpose**: Generate Business Analysis section
**Strategy**: Hybrid (70% Graph + 30% Vector)
**Output**: `output/sections/section_3_business_analysis.json`

#### `24_generate_section_4.sh`
**Purpose**: Generate Risk Factors section
**Strategy**: Graph-only (80%)
**Output**: `output/sections/section_4_risk_factors.json`

#### `25_generate_section_5.sh`
**Purpose**: Generate Corporate Governance section
**Strategy**: Vector-only (70%)
**Output**: `output/sections/section_5_corporate_governance.json`

#### `26_generate_section_6.sh`
**Purpose**: Generate Future Outlook section
**Strategy**: Graph-only (75%)
**Output**: `output/sections/section_6_future_outlook.json`

#### `27_assemble_final_report.sh`
**Purpose**: Combine all sections into final report
**Actions**:
- Load all section JSONs
- Validate completeness
- Assemble final structure
- Save complete report

**Output**: `output/reports/garudafood_report_2024.json`

### Verification Scripts (30-31)

#### `30_verify_outputs.sh`
**Purpose**: Verify all outputs are complete and valid
**Checks**:
- Graph-RAG outputs
- Section outputs
- Final report
- Data integrity

**Output**: Comprehensive validation report

#### `31_generate_diagrams.sh`
**Purpose**: Generate visualization diagrams
**Actions**:
- Run GraphViz on all .dot files
- Generate PNG, SVG, PDF
- List generated files

**Output**: Diagram images in `presentations/`

### Utility Scripts

#### `99_cleanup.sh`
**Purpose**: Clean up temporary files and caches
**Actions**:
- Remove temporary files
- Clear Python cache
- Optional: Clear Neo4j database
- Optional: Remove generated files

**Flags**:
- `--all`: Remove everything including outputs
- `--temp`: Remove only temporary files (default)
- `--cache`: Clear Python cache

## 🔧 Helper Modules

### `helpers/common.sh`
Shared functions and variables:
- Color codes for output
- Path definitions
- Common validation functions
- Error handling

### `helpers/logging.sh`
Logging utilities:
- `log_info()`, `log_success()`, `log_error()`
- `log_header()`, `log_section()`
- Timestamp formatting
- Log file management

## 🎨 Output Color Coding

All scripts use consistent color coding:
- 🔵 **Blue**: Headers and section titles
- 🟢 **Green**: Success messages (✓)
- 🟡 **Yellow**: Info/warnings (→)
- 🔴 **Red**: Errors (✗)

## 📊 Progress Tracking

Each script creates a progress file:
```
output/progress/
├── 00_setup_verify.done
├── 01_setup_neo4j.done
├── 10_run_graphrag_ingestion.done
└── ...
```

Check progress:
```bash
ls -1 output/progress/*.done | wc -l
# Shows number of completed steps
```

## 🔍 Debugging

### Enable Verbose Mode

```bash
# Set verbose mode
export FINDDR_VERBOSE=1

# Run any script
./11_run_graphrag_extraction.sh
```

### Check Logs

All scripts create individual logs:
```bash
# View specific script log
cat output/logs/11_run_graphrag_extraction.log

# View all logs
tail -f output/logs/*.log
```

### Dry Run Mode

```bash
# Test without executing
export FINDDR_DRY_RUN=1

./21_generate_section_1.sh
# Shows what would be done without actually doing it
```

## ⚡ Quick Commands

### Run All Setup
```bash
for script in 0{0..3}_*.sh; do ./$script || break; done
```

### Run All Graph-RAG
```bash
for script in 1{0..4}_*.sh; do ./$script || break; done
```

### Run All FINDDR Sections
```bash
for script in 2{0..7}_*.sh; do ./$script || break; done
```

### Run Complete Pipeline
```bash
for script in {00..27}_*.sh; do ./$script || break; done
```

## 🛠️ Customization

### Environment Variables

Set these before running scripts:

```bash
# Custom Neo4j settings
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_PASSWORD="your_password"

# Custom company/year
export COMPANY_NAME="Tesla Inc."
export FISCAL_YEAR=2023

# Custom paths
export DATA_DIR="/path/to/data"
export OUTPUT_DIR="/path/to/output"

# Execution options
export SKIP_EXISTING=true  # Skip if output exists
export FORCE_RERUN=true    # Force rerun even if completed
export PARALLEL=true       # Run sections in parallel
```

### Configuration Files

Each script reads from `scripts/config.env`:

```bash
# Create custom config
cat > scripts/config.env << 'EOF'
NEO4J_PASSWORD=mypassword
COMPANY_NAME=Apple Inc.
FISCAL_YEAR=2024
OUTPUT_FORMAT=json
PARALLEL_SECTIONS=false
EOF

# Scripts will automatically load this config
```

## 📈 Monitoring

### Real-time Progress

```bash
# Watch progress in separate terminal
watch -n 2 'ls -1 output/progress/*.done | wc -l'

# Watch logs
tail -f output/logs/*.log
```

### System Resources

```bash
# Monitor system resources while running
watch -n 1 'echo "CPU:" && top -l 1 | grep "CPU usage" && echo "Memory:" && top -l 1 | grep "PhysMem"'
```

## 🚨 Error Handling

If a script fails:

1. **Check the log**: `cat output/logs/[script_name].log`
2. **Check progress**: `ls output/progress/`
3. **Fix the issue**
4. **Rerun from failed step**: `./[script_name].sh`
5. **Or resume pipeline**: Continue from next script

Each script is idempotent - safe to rerun multiple times.

## 🧪 Testing

### Unit Test Individual Scripts

```bash
# Test without side effects
export FINDDR_DRY_RUN=1
./11_run_graphrag_extraction.sh

# Verify output format only
export FINDDR_TEST_MODE=1
./21_generate_section_1.sh
```

### Integration Testing

```bash
# Run subset of pipeline
./10_run_graphrag_ingestion.sh
./11_run_graphrag_extraction.sh
./30_verify_outputs.sh  # Check if outputs are valid
```

## 📝 Notes

- All scripts are independent and can be run separately
- Scripts check for required inputs before running
- Output files are timestamped for version tracking
- Failed scripts don't break the entire pipeline
- Progress is saved so you can resume anytime

## 🆘 Troubleshooting

See `README-run-flow.md` in the parent directory for detailed troubleshooting guide.

Quick fixes:
- **Script not executable**: `chmod +x scripts/*.sh`
- **Neo4j not running**: `./01_setup_neo4j.sh`
- **Dependencies missing**: `./02_install_dependencies.sh`
- **Clean start**: `./99_cleanup.sh --all && ./00_setup_verify.sh`

---

**Created**: 2025-10-13
**Version**: 1.0
**Author**: FINDDR Team
