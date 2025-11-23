import os
import csv
from selenium import webdriver
from parsel import Selector
import requests
from fake_useragent import UserAgent
from datetime import datetime
import json

# given a property name, the method searches for it in the response and return the value
def getElementData(response, propertyName):  
    pathStr = './/td[contains(.,"' + propertyName + '")]/following-sibling::td/span/text()'
    propertyValue = response.xpath(pathStr).extract_first()                
    if propertyValue is None or not propertyValue.strip():
        pathStr = './/div[contains(.,"' + propertyName + '")]/following-sibling::div/span/text()'
        propertyValue = response.xpath(pathStr).extract_first()   
    if propertyValue is None or not propertyValue.strip():
        propertyData = response.xpath('//div[contains(@class, "property-facts-row")]')
        pathStr = './/div[contains(.,"' + propertyName + '")]/following-sibling::div/span/text()'
        propertyValue = response.xpath(pathStr).extract_first() 
       
    if not propertyValue:        
        print(f"Failed to extract property: {propertyName}")

    return propertyValue

# given a url, page number, the method gets the response from the website
# finds all listing links and then loops through the links in order to get the property facts  
def extractData(url, borough, page, headers, prevLinks):
    full_url = url + str(page) + '/' 
    driver.get(full_url)
    page_source = driver.page_source      
    json_data_str = Selector(text=page_source).xpath('.//*[@type="application/ld+json"]/text()[contains(.,"RealEstateListing")]').extract_first()

    linksOnThePage = []
    try:
        jsondata = json.loads(json_data_str)
        # Ensure the JSON data contains 'mainEntity' with 'itemListElement'
        if 'mainEntity' in jsondata and 'itemListElement' in jsondata['mainEntity']:
            # Loop through each item and extract the 'url' field
            for item in jsondata['mainEntity']['itemListElement']:
                if 'url' in item:
                    linksOnThePage.append(item['url'])

        else:
            print("No JSON data found")
    except:
        print("exception")    

    print("URL:", full_url, "; # of Links -->", len(linksOnThePage))
   
    if prevLinks == linksOnThePage:
        print("Moving to Next Loopnet URL")
        return
    
    alreadyProcessed = []
    
    # Loop through all the listing links within every page
    for link in linksOnThePage:
        if link not in alreadyProcessed:
            alreadyProcessed.append(link)
            if borough == "ManhattanSale":                
                category = "Sale"
            else:
                category = "Lease"
            borough = "Manhattan"
            date_time = date.today().strftime('%m/%d/%Y')
            listingID = link[-9:].rstrip("\\///").strip()
            #print("date_time:",date_time,";ListingID:", listingID, ";Link:",link)                

            try:
                driver.get(link)
                full_html = driver.page_source
                response = Selector(text=full_html)
                print("Got response... ListingID:",listingID , ";URL:", link)
            except:
                print("Exception in getting response... skipping URL:", link)
                continue
            
            date_on_market = ""
            if date_on_market is None or not date_on_market.strip():
                date_on_market = response.xpath('.//ul[contains(@class,"property-timestamp")]//h4/span[contains(text(),"Date on Market")]/../text()').extract_first()
            if date_on_market is None or not date_on_market.strip():
                date_on_market = response.xpath('.//td[contains(.,"Date on Market")]/following-sibling::td/span/text()').extract_first()                
            if date_on_market is None or not date_on_market.strip():
                date_on_market = response.xpath('.//div[contains(.,"Date on Market")]/following-sibling::div/span/text()').extract_first()
            
            try:
                html_content = requests.get(link, headers=headers).text
                response = Selector(text=html_content)
                full_html = response.get()                
                print("Got response... ListingID:",listingID , ";URL:", link)
            except:
                print("Exception in getting response... skipping URL:", link)
                continue        
        
            property_type = getElementData(response,"Property Type")                        
            price = getElementData(response,"Price")
            apartment_style = getElementData(response,"Apartment Style")
            price_per_unit = getElementData(response,"Price Per Unit")                
            building_class = getElementData(response,"Building Class")                
            sale_type = getElementData(response,"Sale Type")                
            lot_size = getElementData(response,"Lot Size")                
            building_size = getElementData(response,"Building Size")                
            no_units = getElementData(response,"No. Units")                
            no_stores = getElementData(response,"No. Stories")                
            year_built = getElementData(response,"Year Built")
            if year_built is None or not year_built.strip():
                year_built = getElementData(response,"Year Built Renovated")                 
            property_subtype = getElementData(response,"Property Subtype")
                
            # Extracting data for all available spaces within a property
            spaces = response.xpath('//div[contains(@class,"space-container")]')
            space_available = ""    
            if len(spaces) > 0:                   
                for space in spaces:
                    space_name = space.xpath('.//h4//span[contains(@class,"available-spaces-text")]/text()').get()
                    if not(space_name is None):
                        space_name = space_name.rstrip("\r\n").strip()
                    space_size = space.xpath('.//td[contains(text(),"Size")]/following-sibling::td/text()').get()
                    if not(space_size is None):
                        space_size = space_size.rstrip("\r\n").strip()
                    if not(space_size is None or not space_size.strip()):
                        lot_size = space_size
                    space_rental_rate = space.xpath('.//td[contains(text(),"Rental Rate")]/following-sibling::td/span/text()').get()
                    if not(space_rental_rate is None):
                        space_rental_rate = space_rental_rate.rstrip("\r\n").strip()
                    if not(space_rental_rate is None or not space_rental_rate.strip()):
                        price_per_unit = space_rental_rate.strip()
                    space_space_use = space.xpath('.//td[contains(text(),"Space Use")]/following-sibling::td/text()').get()
                    if not(space_space_use is None):
                        space_space_use = space_space_use.rstrip("\r\n").strip()
                    
                    space_available = space.xpath('.//td[contains(text(),"Available")]/following-sibling::td/text()').get()                    
                    if not(space_available is None):
                        space_available = space_available.rstrip("\r\n").strip()
                    
                    if not(space_available is None or not space_available.strip()):
                        if not ('now' in space_available.lower() 
                                or 'tbd' in space_available.lower()
                                or 'day' in space_available.lower()
                                or 'week' in space_available.lower()
                                or 'pending' in space_available.lower()
                                or 'month' in space_available.lower()):                                                            
                            date_obj = datetime.strptime(space_available, '%B %d, %Y')                            
                            space_available = date_obj.strftime('%m/%d/%Y')                        
                    
                    
                    with open("RealEstateData.csv", "a", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow([date_time, borough, category, link, space_space_use, space_name, price, apartment_style, price_per_unit, building_class, sale_type, lot_size, building_size, date_on_market, no_units, no_stores, property_type, space_available, year_built, property_subtype])
                        print([date_time, borough, category, link, space_space_use, space_name, price, apartment_style, price_per_unit, building_class, sale_type, lot_size, building_size, date_on_market, no_units, no_stores, property_type, space_available, year_built, property_subtype])                
            else:
                with open("RealEstateData.csv", "a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow([date_time, borough,category, link, '', '', price, apartment_style, price_per_unit, building_class, sale_type, lot_size, building_size, date_on_market, no_units, no_stores, property_type, space_available, year_built, property_subtype])
                    print([date_time, borough, category, link, '', '', price, apartment_style, price_per_unit, building_class, sale_type, lot_size, building_size, date_on_market, no_units, no_stores, property_type, space_available, year_built, property_subtype])                
            
        else:
            print("Exits ...")

    if links:
        page = page + 1
        print("Page Requesting:", page)        
        extractData(url, borough, page,headers,links)


if __name__ == '__main__':
    # Create file if it does not exist in write mode and write header
    if "RealEstateData.csv" not in os.listdir(os.getcwd()):
        with open("RealEstateData.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(['ExtractDate', 'Borough', 'Category', 'Link', 'SpaceUse', 'SpaceName', 'Price', 'ApartmentStyle', 'PricePerUnit', 'BuildingClass', 'SaleType', 'LotSize', 'BuildingSize','DateOnMarket', 'NumOfUnits', 'NumOfStories', 'PropertyType', 'AvailableFrom', 'YearBuilt', 'PropertySubtype'])

    options = webdriver.ChromeOptions()
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    driver = webdriver.Chrome(options=options)
    urls = {
           'https://www.loopnet.com/search/office-buildings/manhattan__new-york-ny/for-lease/': "ManhattanLease"
         , 'https://www.loopnet.com/search/office-buildings/manhattan__new-york-ny/for-sale/':  "ManhattanSale"
    }

    # Loop through all the URL to get real estate data on Manhattan office buildings
    for k, v in urls.items():
        ua = UserAgent()
        headers = {'User-Agent': ua.random}
        print("LoopNet URL to process:", k)
        extractData(k, v, 1, headers,[])

    driver.close()



