import os
import argparse
import json
from src.study_pack.api.rag_service import RAGService

def main():
    parser = argparse.ArgumentParser(description="Ed-Tech RAG Pipeline")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Ingest Command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest lecture files")
    ingest_parser.add_argument("--lecture_id", required=True, help="Unique ID for the lecture")
    ingest_parser.add_argument("--files", nargs="+", required=True, help="List of files to ingest")
    
    # Generate Command
    generate_parser = subparsers.add_parser("generate", help="Generate study pack")
    generate_parser.add_argument("--lecture_id", required=True, help="Unique ID for the lecture")
    
    args = parser.parse_args()
    
    service = RAGService()
    
    if args.command == "ingest":
        # Validate files exist
        valid_files = []
        for f in args.files:
            if os.path.exists(f):
                valid_files.append(os.path.abspath(f))
            else:
                print(f"Warning: File not found: {f}")
        
        if valid_files:
            service.ingest_lecture(args.lecture_id, valid_files)
        else:
            print("No valid files to ingest.")
            
    elif args.command == "generate":
        response = service.generate_study_pack(args.lecture_id)
        print(json.dumps(response.model_dump(), indent=2))
        
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
