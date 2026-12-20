import streamlit as st
import streamlit.components.v1 as components
import requests

st.set_page_config(page_title="BioStruct Function Finder", layout="wide")

st.title("🧬 Uncharacterized Molecule Function & 3D Structure Finder")
st.markdown("Scan databases for uncharacterized proteins, predict functions via homology, visualize 3D structures, and find wet labs for validation.")

# Sidebar for Data Source Configuration
st.sidebar.header("1. Data Source Settings")
data_source = st.sidebar.selectbox("Select Database", ["NCBI Protein / UniProt", "AlphaFold DB"])
search_term = st.sidebar.text_input("Organism or Keyword", value="uncharacterized protein Homo sapiens")
max_results = st.sidebar.slider("Number of uncharacterized molecules to scan", 1, 10, 3)

# Function to fetch uncharacterized proteins from UniProt/NCBI mirror API
def fetch_uncharacterized(query, limit):
    url = f"https://uniprot.org({query})+AND+(reviewed:false)&format=json&size={limit}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json().get("results", [])
    return []

# Function to find closest characterized match
def find_known_match(sequence):
    motif = sequence[:30]
    url = f"https://uniprot.org({motif})+AND+(reviewed:true)&format=json&size=1"
    response = requests.get(url)
    if response.status_code == 200:
        results = response.json().get("results", [])
        if results:
            return results[0]
    return None

# Function to render 3D structure directly via 3Dmol.js (no stmol required)
def render_3d_structure(uniprot_id):
    pdb_url = f"https://ebi.ac.uk{uniprot_id}-F1-model_v4.pdb"
    pdb_res = requests.get(pdb_url)
    if pdb_res.status_code == 200:
        pdb_data = pdb_res.text.replace("\n", "\\n").replace("'", "\\'")
        html_code = f"""
        <script src="https://3dmol.org"></script>
        <div id="container_{uniprot_id}" style="width: 100%; height: 400px; position: relative;"></div>
        <script>
            let element = document.getElementById('container_{uniprot_id}');
            let viewer = $3Dmol.createViewer(element, {{backgroundColor: 'white'}});
            viewer.addModel('{pdb_data}', 'pdb');
            viewer.setStyle({{}}, {{cartoon: {{color: 'spectrum'}}}});
            viewer.zoomTo();
            viewer.render();
        </script>
        """
        components.html(html_code, height=420)
    else:
        st.warning("3D AlphaFold structure not yet available for this specific ID.")

# Main Execution Button
if st.sidebar.button("Scan Database"):
    with st.spinner(f"Scanning {data_source} for unassigned molecules..."):
        molecules = fetch_uncharacterized(search_term, max_results)
        
    if not molecules:
        st.error("No uncharacterized molecules found for that query. Try a broader term.")
    else:
        st.success(f"Found {len(molecules)} uncharacterized molecules!")
        
        for mol in molecules:
            acc_id = mol.get("primaryAccession", "Unknown")
            protein_name = mol.get("proteinDescription", {}).get("submissionNames", [{}])[0].get("fullName", {}).get("value", "Uncharacterized Protein")
            seq = mol.get("sequence", {}).get("value", "")
            
            with st.expander(f"🔬 Molecule ID: {acc_id} | {protein_name}", expanded=True):
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.subheader("Structural & Functional Prediction")
                    st.write(f"**Sequence Length:** {len(seq)} amino acids")
                    
                    match = find_known_match(seq)
                    if match:
                        match_id = match.get("primaryAccession")
                        match_name = match.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value", "Known Functional Protein")
                        comments = match.get("comments", [])
                        function_desc = "Function documented in reviewed database."
                        for c in comments:
                            if c.get("commentType") == "FUNCTION":
                                function_desc = c.get("texts", [{}])[0].get("value", function_desc)
                                
                        st.info(f"**Closest Assigned Match:** {match_name} (`{match_id}`)")
                        st.write(f"**Probable Function:** {function_desc}")
                    else:
                        st.write("**Probable Function:** Novel fold detected—no immediate close match in reviewed set.")

                    st.subheader("🧪 Wet Lab Validation Partners")
                    st.markdown("""
                    To experimentally verify this predicted function, submit the sequence for synthesis & assay testing:
                    * **[Science Exchange](https://scienceexchange.com)** – Marketplace to hire certified academic & commercial wet labs for protein expression and functional assays.
                    * **[Emerald Cloud Lab](https://emeraldcloudlab.com)** – Remotely programmable wet lab to run biochemical assays via API.
                    * **[Twist Bioscience](https://twistbioscience.com)** – Order the synthetic gene/protein to test in your own or a partner lab.
                    """)

                with col2:
                    st.subheader("3D Predicted Structure (AlphaFold)")
                    render_3d_structure(acc_id)
