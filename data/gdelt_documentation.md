Visualization credit GDELT Project.

## Documentation

**All there is to know about using GDELT.**

  

You'll find all of GDELT's documentation in this section, from user manuals to codebooks, lookup files to normalization spreadsheets.

  

###### **GDELT 1\.0 Event Database**

The following documentation describes the GDELT 1\.0 Event Database, its major data fields and their descriptions and formats, and the codebook for the CAMEO event taxonomy. Remember that GDELT 1\.0 only updates daily and does NOT include events reported in the 65 live translated languages.  

* [GDELT 1\.0 Data Format Documentation](http://data.gdeltproject.org/documentation/GDELT-Data_Format_Codebook.pdf)
* [CAMEO Code Reference](http://data.gdeltproject.org/documentation/CAMEO.Manual.1.1b3.pdf)
* [ISA 2013 Paper Introducing GDELT](http://data.gdeltproject.org/documentation/ISA.2013.GDELT.pdf)
* [GDELT 1\.0 Column Labels Header Row 1979 \- March 2013](https://www.gdeltproject.org/data/lookups/CSV.header.historical.txt)
* [GDELT 1\.0 Column Labels Header Row April 1, 2013 \- Present](https://www.gdeltproject.org/data/lookups/CSV.header.dailyupdates.txt)
* [GDELT 1\.0 Column Labels With Their Column IDs](https://www.gdeltproject.org/data/lookups/CSV.header.fieldids.xlsx)

###### **GDELT 2\.0 Event Database**

GDELT 2\.0 adds a wealth of new features to the event database and includes events reported in articles published in the 65 live translated languages. The core event table is largely the same with a few additional columns, but there is a new "mentions" table and several other changes and the data updates every 15 minutes.

* [GDELT 2\.0 Documentation](https://blog.gdeltproject.org/gdelt-2-0-our-global-world-in-realtime/)

  
  

###### **GDELT 1\.0 GKG**

The following documentation describes the GDELT 1\.0 Global Knowledge Graph (GKG), its major data fields and their descriptions and formats. Remember that GDELT 1\.0 only updates daily and does NOT include coverage from the 65 live translated languages.  

* [Data Format Documentation](http://data.gdeltproject.org/documentation/GDELT-Global_Knowledge_Graph_Codebook.pdf)

###### **GDELT 2\.0 GKG**

GDELT 2\.0's Global Knowledge Graph (GKG) adds a vast wealth of new features, incorporates the 65 live translated languages and updates every 15 minutes.

* [GDELT 2\.0 Documentation](https://blog.gdeltproject.org/gdelt-2-0-our-global-world-in-realtime/)

  
  

###### **GDELT Visual GKG 1\.0**

The GDELT Visual Knowledge Graph applies Google's most powerful deep learning algorithms to global news imagery in order to catalog the visual narratives of the world's media in realtime.  

* [GDELT Visual GKG Documentation](https://blog.gdeltproject.org/gdelt-visual-knowledge-graph-vgkg-v1-0-available/)

###### **GDELT 2\.0 GKG Special Collections**

In addition to the news\-based Global Knowledge Graph (GKG) updated every 15 minutes and based on global news reporting, there are numerous special GKG collections available that focus on specific specialized sources of information or topics, from 21 billion words of academic literature to 215 years of books.

* [GDELT 2\.0 GKG Special Collections Documentation](https://blog.gdeltproject.org/the-datasets-of-gdelt-as-of-february-2016/)

  
  

###### **EVENT CAMEO Actor Code Lookups**

The GDELT 1\.0 and 2\.0 Event Databases use the CAMEO event taxonomy, which records the actors involved in an event as a series of 3\-character codes. These tab\-delimited lookup files contain the human\-friendly textual labels for each of those codes to make it easier to work with the data for those who have not previously worked with CAMEO. Remember that [CAMEO Country Codes](https://www.gdeltproject.org/data/lookups/CAMEO.country.txt) are only used in the "Actor" fields, while [FIPS Country Codes](https://www.gdeltproject.org/data/lookups/FIPS.country.txt) are used in the "Geo" fields.

* [CAMEO Country Codes](https://www.gdeltproject.org/data/lookups/CAMEO.country.txt) / [FIPS GEO Country Codes](https://www.gdeltproject.org/data/lookups/FIPS.country.txt)
* [CAMEO Type Codes](https://www.gdeltproject.org/data/lookups/CAMEO.type.txt)
* [CAMEO Known Group Codes](https://www.gdeltproject.org/data/lookups/CAMEO.knowngroup.txt)
* [CAMEO Ethnic Codes](https://www.gdeltproject.org/data/lookups/CAMEO.ethnic.txt)
* [CAMEO Religion Codes](https://www.gdeltproject.org/data/lookups/CAMEO.religion.txt)

###### **EVENT CAMEO Event Code Lookups**

The GDELT 1\.0 and 2\.0 Event Databases use the CAMEO event taxonomy, which is a collection of more than 300 types of events organized into a hierarchical taxonomy and recorded in the files as a numeric code. These tab\-delimited lookup files contain the human\-friendly textual labels for each of those codes to make it easier to work with the data for those who have not previously worked with CAMEO.

* [CAMEO Event Codes](https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt)
* [CAMEO Goldstein Scale](https://www.gdeltproject.org/data/lookups/CAMEO.goldsteinscale.txt)

  
  

###### **GDELT 1\.0 Event Database Normalization Files**

The comma\-delimited (CSV) files below are updated daily and record the total number of events in the GDELT 1\.0 Event Database across all event types broken down by time and country. This is important for normalization tasks, to compensate the exponential increase in the availability of global news material over time. Due to GDELT 2\.0's live updating, we do not currently make normalization files available for GDELT 2\.0, but you can easily construct your own normalization files by performing a basic summation over the 15 minute update files.

* [Daily](http://data.gdeltproject.org/normfiles/daily.csv)
* [Daily by Country](http://data.gdeltproject.org/normfiles/daily_country.csv)
* [Monthly](http://data.gdeltproject.org/normfiles/monthly.csv)
* [Monthly by Country](http://data.gdeltproject.org/normfiles/monthly_country.csv)
* [Yearly](http://data.gdeltproject.org/normfiles/yearly.csv)
* [Yearly by Country](http://data.gdeltproject.org/normfiles/yearly_country.csv)

###### **Getting Started with GDELT**

GDELT is the largest, highest resolution, and most detailed open dataset of global human society ever created. This means that working with it can require a lot of careful attention to things like normalization that are often unfamiliar to many disciplines. Later this year we will be releasing a "Getting Started With GDELT" guide to walk you through how to work with the breathtakingly massive look at global society that is GDELT. For now, keep a close eye on the GDELT Blog, where we post regular tutorials, examples and updates.

* [The GDELT Blog](https://blog.gdeltproject.org/)

Home

* [Intro](/)
* [Watching](/#watching)
* [Computing](/#computing)
* [Downloading](/#downloading)
* [Blogging](/#blogging)

Blog

* [The GDELT Blog](https://blog.gdeltproject.org/)

Data

* [Intro](data.html)
* [GDELT Analysis Service](data.html#gdeltanalysisservice)
* [Google BigQuery](data.html#googlebigquery)
* [Raw Data Files](data.html#rawdatafiles)
* [Documentation](data.html#documentation)

Solutions

* [Intro](solutions.html)
* [Situational Awareness](solutions.html#situationalawareness)
* [Influencer Networks](solutions.html#influencers)
* [Risk Assessment \& Global Trends](solutions.html#globaltrends)
* [Policy Reaction](solutions.html#policyreaction)
* [Humanitarian \& Crisis Response](solutions.html#crisisresponse)

The GDELT Story

* [Intro](about.html)
* [The Creation of GDELT](about.html#creation)
* [Contact Us](about.html#contact)
* [Terms of Use](about.html#termsofuse)

Contact

* [Get in Touch](about.html#contact)

[Terms of Use](about.html#termsofuse)

[Contact Us](about.html#contact)

 [The GDELT Project](/ "GDELT") 

[![](/images/transparent.gif)](https://jigsaw.google.com/)

 © The GDELT Project 2013\-2022