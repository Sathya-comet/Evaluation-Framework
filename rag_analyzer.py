#!/usr/bin/env python3
"""RAG Analysis Utility"""

import requests
import pandas as pd
import time
import argparse
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class RAGAnalyzer:
    def __init__(self):
        self.config = self.get_config()
        
    def get_config(self):
        required_vars = ['RAG_API_ENDPOINT', 'KORE_ACCOUNT_ID', 'KORE_APP_ID', 'KORE_BEARER_TOKEN']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            raise ValueError(f"Missing environment variables: {', '.join(missing_vars)}")
        
        base_endpoint = os.getenv('RAG_API_ENDPOINT')
        app_id = os.getenv('KORE_APP_ID')
        
        return {
            'api_endpoint': f"{base_endpoint}/{app_id}/answer",
            'headers': {
                'Accountid': os.getenv('KORE_ACCOUNT_ID'),
                'Authorization': f'bearer {os.getenv("KORE_BEARER_TOKEN")}',
                'Content-Type': 'application/json;charset=UTF-8',
                'X-App-Id': app_id,
                'StreamId': app_id
            },
            'timeout': int(os.getenv('API_TIMEOUT', '30')),
            'delay': int(os.getenv('DEFAULT_DELAY', '1'))
        }
    
    def call_api(self, query):
        try:
            print(f"  → Calling API: {query[:50]}...")
            response = requests.post(
                self.config['api_endpoint'],
                headers=self.config['headers'],
                json={"query": query},
                timeout=self.config['timeout']
            )
            
            print(f"  → Status: {response.status_code}")
            response.raise_for_status()
            
            return {
                "success": True,
                "data": response.json(),
                "status_code": response.status_code,
                "response_time": response.elapsed.total_seconds()
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "status_code": "ERROR",
                "response_time": 0
            }
    
    def extract_answer(self, response):
        if not response.get("success"):
            return response.get("error", "API Error"), "No sources found"
        
        data = response.get("data", {})
        
        # Try to extract answer
        answer = ""
        if "response" in data and "answer" in data["response"]:
            answer = data["response"]["answer"]
        elif "answer" in data:
            answer = data["answer"]
        else:
            answer = "No answer found"
        
        # Try to extract sources
        sources = "No sources found"
        try:
            if "sources" in data:
                source_list = data["sources"]
                if isinstance(source_list, list) and source_list:
                    titles = [src.get("title", "") for src in source_list if isinstance(src, dict)]
                    sources = "; ".join(filter(None, titles))
        except:
            pass
        
        return answer, sources
    
    def process_queries(self, input_file):
        print(f"📖 Reading queries from: {input_file}")
        
        try:
            df = pd.read_excel(input_file, engine='openpyxl')
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return None
        
        # Find query column
        query_col = None
        for col in df.columns:
            if 'query' in col.lower() or 'question' in col.lower():
                query_col = col
                break
        
        if not query_col:
            print(f"❌ No query column found. Columns: {list(df.columns)}")
            return None
        
        print(f"✅ Using query column: '{query_col}'")
        
        # Process queries
        results = []
        valid_queries = df.dropna(subset=[query_col])
        
        print(f"🔄 Processing {len(valid_queries)} queries...")
        print("=" * 50)
        
        for idx, row in valid_queries.iterrows():
            query = row[query_col]
            print(f"\n[{idx+1}/{len(valid_queries)}] {query}")
            
            start_time = time.time()
            api_response = self.call_api(query)
            answer, sources = self.extract_answer(api_response)
            processing_time = round(time.time() - start_time, 2)
            
            result = {
                'Row_Number': idx + 1,
                'Query': query,
                'API_Success': 'YES' if api_response.get('success') else 'NO',
                'Status_Code': api_response.get('status_code', 'Unknown'),
                'Answer': answer,
                'Sources': sources,
                'Processing_Time_Seconds': processing_time,
                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            results.append(result)
            
            status = "✅ SUCCESS" if result['API_Success'] == 'YES' else "❌ FAILED"
            print(f"  {status} ({processing_time}s)")
            
            if idx < len(valid_queries) - 1:
                time.sleep(self.config['delay'])
        
        return pd.DataFrame(results)
    
    def save_results(self, df, output_file):
        if df is None:
            return False
        
        print(f"💾 Saving to: {output_file}")
        
        try:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Results', index=False)
                
                # Summary
                total = len(df)
                success_rate = len(df[df['API_Success'] == 'YES']) / total * 100
                avg_time = df['Processing_Time_Seconds'].mean()
                
                summary = pd.DataFrame({
                    'Metric': ['Total Queries', 'Success Rate (%)', 'Avg Time (s)'],
                    'Value': [total, f"{success_rate:.1f}%", f"{avg_time:.2f}s"]
                })
                summary.to_excel(writer, sheet_name='Summary', index=False)
            
            print("✅ Results saved!")
            return True
        except Exception as e:
            print(f"❌ Save error: {e}")
            return False

def create_sample():
    sample_data = [
        {"query": "What is the company's code of conduct policy?"},
        {"query": "How do I report harassment?"},
        {"query": "What are vacation policies?"},
        {"query": "Who is the HR contact?"},
        {"query": "When is the next holiday?"}
    ]
    
    filename = "../data/input/sample_input.xlsx"
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    df = pd.DataFrame(sample_data)
    df.to_excel(filename, index=False, engine='openpyxl')
    print(f"✅ Sample created: {filename}")

def main():
    parser = argparse.ArgumentParser(description='RAG Analysis Utility')
    parser.add_argument('--input', '-i', help='Input Excel file')
    parser.add_argument('--output', '-o', help='Output Excel file')
    parser.add_argument('--create-sample', action='store_true', help='Create sample file')
    
    args = parser.parse_args()
    
    print("🚀 RAG Analysis Utility")
    print("=" * 30)
    
    if args.create_sample:
        create_sample()
        return
    
    if not args.input:
        print("❌ Use --input <file> or --create-sample")
        return
    
    if not os.path.exists(args.input):
        print(f"❌ File not found: {args.input}")
        return
    
    if not args.output:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"../data/output/results_{timestamp}.xlsx"
    
    try:
        analyzer = RAGAnalyzer()
        results = analyzer.process_queries(args.input)
        
        if results is not None:
            analyzer.save_results(results, args.output)
            print(f"\n🎉 Complete! Results: {args.output}")
        else:
            print("\n❌ Analysis failed")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("Make sure to run ./setup_env.sh first!")

if __name__ == "__main__":
    main()
