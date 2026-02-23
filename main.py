
import sys
import os
from lotto_downloader import LottoDownloader
from lotto_processor import LottoProcessor
from lotto_generator import LottoGenerator
from lotto_mailer import LottoMailer

def main():
    print("=== Lotto Generator Started ===")
    
    # 1. Download Data
    downloader = LottoDownloader(download_dir="./")
    try:
        print("\n[Step 1] Initializing Browser and Downloading Data...")
        downloader.start_driver()
        excel_file = downloader.download_excel()
        if not excel_file:
            print("Failed to download file. Exiting.")
            return
    except Exception as e:
        print(f"Error during download: {e}")
        # Check if we have a local fallback? No, just exit per requirements
        return
    finally:
        downloader.close_driver()

    # 2. Process Data
    try:
        print(f"\n[Step 2] Processing Data from {excel_file}...")
        processor = LottoProcessor(excel_file)
        df = processor.load_and_process()
        
        # Show some stats
        print(f"Total History Records: {len(df)}")
        print("Duplicate Check sample (first 5 with duplicates if any):")
        dups = df[df['DuplicateOf'].notnull()]
        if not dups.empty:
            print(dups[['DrawNo', 'SortedNumbers', 'DuplicateOf']].head())
        else:
            print("No identical previous draws found.")
            
        latest_draw = processor.get_latest_draw()
        history_set = processor.get_history_set()
        weights = processor.get_weights()
        
        print("\nTop 5 Frequent Numbers (High Weight):")
        sorted_weights = sorted(weights.items(), key=lambda x: x[1], reverse=True)
        print(sorted_weights[:5])

    except Exception as e:
        print(f"Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return

    # 3. Generate New Numbers
    try:
        print("\n[Step 3] Generating New Lucky Numbers...")
        generator = LottoGenerator(history_set, weights)
        
        games = generator.get_recommended_numbers(games=5)
        print(f"\n========================================")
        for i, numbers in enumerate(games, 1):
            print(f"   Game {i}: {numbers}")
        print(f"========================================")
        
    except Exception as e:
        print(f"Error during generation: {e}")
        return

    # 4. Send Email
    try:
        print("\n[Step 4] Sending Email...")
        mailer = LottoMailer()
        mailer.send(games, latest_draw)
    except Exception as e:
        print(f"Error during email sending: {e}")

if __name__ == "__main__":
    main()
