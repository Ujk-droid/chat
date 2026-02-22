from flask import Blueprint, request, jsonify
import os
import shutil
from pathlib import Path
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint for file routes
files_bp = Blueprint('files', __name__)

@files_bp.route('/folders/counts', methods=['GET'])
def get_folder_counts():
    """Get counts for all folders."""
    vault_path = os.getenv("VAULT_PATH", "./vault")
    needs_action_path = Path(vault_path) / "Needs_Action"
    in_progress_path = Path(vault_path) / "In_Progress"
    done_path = Path(vault_path) / "Done"
    approved_path = Path(vault_path) / "Approved"

    counts = {
        'needs_action': len(list(needs_action_path.glob("*.md"))) if needs_action_path.exists() else 0,
        'in_progress': len(list(in_progress_path.glob("*.md"))) if in_progress_path.exists() else 0,
        'done': len(list(done_path.glob("*.md"))) if done_path.exists() else 0,
        'approved': len(list(approved_path.glob("*.md"))) if approved_path.exists() else 0
    }

    return jsonify(counts)


@files_bp.route('/needs_action', methods=['GET'])
def get_needs_action_files():
    """Get files from Needs_Action folder."""
    vault_path = os.getenv("VAULT_PATH", "./vault")
    needs_action_path = Path(vault_path) / "Needs_Action"

    files = []
    if needs_action_path.exists():
        for file_path in needs_action_path.glob("*.md"):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # Extract title from first line if it's a markdown header
                title = file_path.name
                if content.startswith('# '):
                    title = content[2:].split('\n')[0].strip()

                files.append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'size': file_path.stat().st_size,
                    'modified': datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                    'title': title,
                    'preview': content[:200] + '...' if len(content) > 200 else content
                })

    return jsonify(files)


@files_bp.route('/approve', methods=['POST'])
def approve_file():
    """Move a file from Needs_Action to Approved folder."""
    data = request.json
    file_path = data.get('file_path')

    if not file_path:
        return jsonify({'error': 'File path is required'}), 400

    try:
        source_path = Path(file_path)
        vault_path = os.getenv("VAULT_PATH", "./vault")
        approved_path = Path(vault_path) / "Approved"
        approved_path.mkdir(parents=True, exist_ok=True)

        destination_path = approved_path / source_path.name
        shutil.move(str(source_path), str(destination_path))

        # Trigger master_launcher.py logic if needed
        # This could be extended to trigger specific workflows
        logger.info(f"File {source_path.name} moved to Approved folder")

        return jsonify({'success': True, 'message': f'File moved to Approved: {source_path.name}'})
    except Exception as e:
        logger.error(f"Error moving file: {str(e)}")
        return jsonify({'error': str(e)}), 500


@files_bp.route('/needs_action/list', methods=['GET'])
def get_needs_action_list():
    """Get a list of the first 5 filenames from Needs_Action folder."""
    vault_path = os.getenv("VAULT_PATH", "./vault")
    needs_action_path = Path(vault_path) / "Needs_Action"

    files = []
    if needs_action_path.exists():
        # Get the first 5 files
        for i, file_path in enumerate(needs_action_path.glob("*.md")):
            if i >= 5:  # Limit to first 5 files
                break
            files.append({
                'name': file_path.name,
                'path': str(file_path),
                'modified': datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
            })

    return jsonify(files)