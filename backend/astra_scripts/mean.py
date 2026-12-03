import xml.etree.ElementTree as ET
from functools import lru_cache
import os

# Load the XML file
current_dir = os.path.dirname(os.path.abspath(__file__))
XML_FILE = os.path.join(current_dir, "cwec_v4.19.1.xml")

@lru_cache(maxsize=1)
def load_cwe_data():
    try:
        tree = ET.parse(XML_FILE)
        return tree.getroot()
    except Exception as e:
        print(f"Error loading XML: {e}")
        return None

def find_cwe(root, cwe_id):
    for weakness in root.iter():
        if weakness.tag.endswith("Weakness") and weakness.attrib.get("ID") == str(cwe_id):
            return weakness
    return None

def get_text(element, tag_name):
    for child in element:
        if child.tag.endswith(tag_name):
            return child.text
    return None

def get_cwe_name(cwe_id):
    if not cwe_id:
        return "N/A"
    
    # Extract number if it comes like CWE-79
    if str(cwe_id).startswith("CWE-"):
        cwe_id = str(cwe_id).replace("CWE-", "")
        
    root = load_cwe_data()
    if not root:
        return "N/A"
        
    weakness = find_cwe(root, cwe_id)
    if weakness:
        return weakness.attrib.get("Name", "N/A")
    return "N/A"

def print_cwe_details(weakness):
    name = weakness.attrib.get("Name")
    cwe_id = weakness.attrib.get("ID")

    description = get_text(weakness, "Description")
    extended_desc = get_text(weakness, "Extended_Description")

    print("\n" + "="*50)
    print(f"CWE-{cwe_id}: {name}")
    print("="*50)

    if description:
        print("\nDescription:\n", description)

    if extended_desc:
        print("\nExtended Description:\n", extended_desc)

    # Optional fields
    likelihood = get_text(weakness, "Likelihood_Of_Exploit")
    if likelihood:
        print("\nLikelihood of Exploit:", likelihood)

    print("="*50 + "\n")

def main():
    root = load_cwe_data()
    if not root:
        return

    while True:
        user_input = input("Enter CWE ID (or 'exit'): ").strip()

        if user_input.lower() == "exit":
            break

        if not user_input.isdigit():
            print("Please enter a valid numeric CWE ID.")
            continue

        weakness = find_cwe(root, user_input)

        if weakness:
            print_cwe_details(weakness)
        else:
            print(f"CWE-{user_input} not found.\n")

if __name__ == "__main__":
    main()