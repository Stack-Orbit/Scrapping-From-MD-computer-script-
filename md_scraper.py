import argparse
import csv
import sys
import cloudscraper
from bs4 import BeautifulSoup
import urllib.parse
import time

def scrape_mdcomputers(search_term, output_file=None):
    """
    Scrapes all pages of product details from mdcomputers.in for a given search term.
    """
    print(f"[*] Starting search for: {search_term}")
    
    encoded_term = urllib.parse.quote(search_term)
    
    # We use cloudscraper to bypass Cloudflare protection which mdcomputers.in uses
    scraper = cloudscraper.create_scraper(browser={
        'browser': 'chrome',
        'platform': 'windows',
        'mobile': False
    })
    
    page = 1
    all_results = []
    
    while True:
        url = f"https://mdcomputers.in/?route=product/search&search={encoded_term}&page={page}"
        print(f"[*] Fetching page {page}...")
        
        try:
            response = scraper.get(url)
            response.raise_for_status()
        except Exception as e:
            print(f"[!] Error fetching page {page}: {e}")
            break
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Verify we are not blocked
        title = soup.title.string if soup.title else ''
        if "Attention Required" in title or "Just a moment" in title:
            print(f"[!] Blocked by Cloudflare on page {page}. Stopping.")
            break

        # Find all product containers
        product_wrappers = soup.find_all('div', class_='product-wrapper')
        
        if not product_wrappers:
            if page == 1:
                print("[-] No products found for this search term.")
            else:
                print(f"[-] No products found on page {page}. Reached the end.")
            break

        print(f"[*] Found {len(product_wrappers)} products on page {page}.")

        for wrapper in product_wrappers:
            # 1. Extract Product Name and Link
            title_tag = wrapper.find('h3', class_='product-entities-title')
            if title_tag and title_tag.find('a'):
                a_tag = title_tag.find('a')
                name = a_tag.text.strip()
                link = a_tag.get('href')
            else:
                name = "Unknown Product"
                link = "N/A"
                
            # 2. Extract Image
            img_link_tag = wrapper.find('a', class_='product-image-link')
            if img_link_tag and img_link_tag.find('img'):
                img_tag = img_link_tag.find('img')
                # Some sites use lazy loading with data-src instead of src
                image_url = img_tag.get('src') or img_tag.get('data-src') or "N/A"
            else:
                image_url = "N/A"
                
            # 3. Extract Price
            price_tag = wrapper.find('span', class_='price')
            if price_tag:
                # The price block usually has <span class="del"> for old price and <span class="ins"> for new price
                ins_tag = price_tag.find('span', class_='ins')
                if ins_tag:
                    price = ins_tag.text.strip()
                else:
                    price = price_tag.text.strip()
                # Clean up newlines and spaces in price string
                price = " ".join(price.split())
            else:
                price = "N/A"
                
            all_results.append({
                'Name': name,
                'Price': price,
                'Link': link,
                'Image URL': image_url
            })
            
            # Print to console dynamically
            try:
                print(f"Name:  {name}")
                print(f"Price: {price}")
                print(f"Link:  {link}")
                print("-" * 40)
            except UnicodeEncodeError:
                # Fallback for Windows Command Prompt which might crash when printing the Rupee (₹) symbol
                safe_name = name.encode('ascii', 'ignore').decode()
                safe_price = price.encode('ascii', 'ignore').decode()
                print(f"Name:  {safe_name}")
                print(f"Price: {safe_price}")
                print(f"Link:  {link}")
                print("-" * 40)
            
        # Check if there is a next page link
        # We look for a link whose href contains "page={page+1}"
        next_page_str = f"page={page+1}"
        next_page_link = soup.find('a', class_='page-link', href=lambda href: href and next_page_str in href)
        
        if not next_page_link:
            print(f"[*] No more pages after page {page}. Finished scraping.")
            break
            
        page += 1
        # Add a small delay to be respectful to the server and avoid bans
        time.sleep(1.5)
        
    print(f"\n[*] Total products scraped: {len(all_results)}")
    
    # Save to CSV if an output file is specified
    if output_file and all_results:
        print(f"[*] Saving results to {output_file}...")
        keys = all_results[0].keys()
        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                dict_writer = csv.DictWriter(f, fieldnames=keys)
                dict_writer.writeheader()
                dict_writer.writerows(all_results)
            print("[*] File saved successfully!")
        except Exception as e:
            print(f"[!] Error saving to file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape products from mdcomputers.in (handles multiple pages)")
    parser.add_argument(
        '-s', '--search', 
        type=str, 
        default="external", 
        help='The search term to look for (default: "external")'
    )
    parser.add_argument(
        '-o', '--output', 
        type=str, 
        default=None, 
        help='Optional CSV file to save the data (e.g., results.csv)'
    )
    
    args = parser.parse_args()
    scrape_mdcomputers(args.search, args.output)
