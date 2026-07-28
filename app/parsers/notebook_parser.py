import json
from typing import Dict, Any, Union
import logging

logger = logging.getLogger(__name__)


def parse_jupyter_notebook(notebook_input: Union[Dict[str, Any], str]) -> str:
    """
    Parses a Jupyter Notebook (.ipynb) payload into a clean, structured text representation
    containing code cells, markdown descriptions, and cell execution outputs.
    """
    try:
        if isinstance(notebook_input, str):
            data = json.loads(notebook_input)
        else:
            data = notebook_input

        cells = data.get("cells", [])
        output_lines = []

        for idx, cell in enumerate(cells):
            cell_type = cell.get("cell_type", "code")
            source = "".join(cell.get("source", []))
            
            output_lines.append(f"=== Cell {idx + 1} [{cell_type.upper()}] ===")
            output_lines.append(f"SOURCE:\n{source}\n")

            if cell_type == "code":
                cell_outputs = cell.get("outputs", [])
                logs = []
                for out in cell_outputs:
                    out_type = out.get("output_type", "")
                    if out_type == "stream":
                        logs.append("".join(out.get("text", [])))
                    elif out_type in ("execute_result", "display_data"):
                        data_dict = out.get("data", {})
                        if "text/plain" in data_dict:
                            logs.append("".join(data_dict["text/plain"]))
                    elif out_type == "error":
                        ename = out.get("ename", "Error")
                        eval = out.get("evalue", "")
                        logs.append(f"EXECUTION ERROR: {ename}: {eval}")
                
                output_str = "\n".join(logs) if logs else "No output recorded."
                output_lines.append(f"EXECUTION OUTPUT:\n{output_str}\n")

        return "\n".join(output_lines)

    except Exception as e:
        logger.error(f"Failed to parse Jupyter notebook: {e}")
        return f"[Notebook Parsing Error: {str(e)}]"
