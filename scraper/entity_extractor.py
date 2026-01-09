"""
Entity Extractor - Extract stock names and financial metrics from forum posts
"""
import re
from typing import List, Dict, Tuple, Optional

# Known stock names and their aliases
STOCK_ALIASES = {
    # Banks
    "IDFC Bank": "IDFC First Bank",
    "IDFC": "IDFC First Bank",
    "HDFC Bank": "HDFC Bank",
    "ICICI Bank": "ICICI Bank",
    "Kotak Bank": "Kotak Mahindra Bank",
    "Kotak": "Kotak Mahindra Bank",
    "SBI": "State Bank of India",
    "Axis Bank": "Axis Bank",
    "IndusInd": "IndusInd Bank",
    "Bandhan": "Bandhan Bank",
    "AU Bank": "AU Small Finance Bank",
    "Ujjivan": "Ujjivan Small Finance Bank",
    "Karnataka Bank": "Karnataka Bank",

    # NBFCs
    "Manappuram": "Manappuram Finance",
    "Muthoot": "Muthoot Finance",
    "Bajaj Finance": "Bajaj Finance",
    "Bajaj Finserv": "Bajaj Finserv",
    "Chola": "Cholamandalam Investment",
    "Shriram Finance": "Shriram Finance",

    # Retail
    "DMart": "Avenue Supermarts",
    "D-Mart": "Avenue Supermarts",
    "Avenue Supermart": "Avenue Supermarts",
    "V2 Retail": "V2 Retail",
    "Trent": "Trent Limited",

    # IT
    "TCS": "Tata Consultancy Services",
    "Infosys": "Infosys",
    "Wipro": "Wipro",
    "HCL Tech": "HCL Technologies",
    "Tech Mahindra": "Tech Mahindra",
    "Persistent": "Persistent Systems",
    "KPIT": "KPIT Technologies",
    "Dixon": "Dixon Technologies",
    "Intellect": "Intellect Design Arena",
    "E2E Networks": "E2E Networks",

    # Power/Energy
    "IEX": "Indian Energy Exchange",
    "Tata Power": "Tata Power",
    "NTPC": "NTPC",
    "Power Grid": "Power Grid Corporation",
    "Adani Green": "Adani Green Energy",
    "Adani Power": "Adani Power",
    "Shilchar": "Shilchar Technologies",
    "Tejas Networks": "Tejas Networks",

    # Exchanges
    "BSE": "BSE Limited",
    "NSE": "National Stock Exchange",
    "MCX": "Multi Commodity Exchange",
    "CDSL": "Central Depository Services",

    # Pharma
    "Sun Pharma": "Sun Pharmaceutical",
    "Dr Reddy": "Dr. Reddy's Laboratories",
    "Cipla": "Cipla",
    "Lupin": "Lupin",
    "Biocon": "Biocon",

    # Others
    "Asian Paints": "Asian Paints",
    "Berger Paints": "Berger Paints",
    "Pidilite": "Pidilite Industries",
    "Titan": "Titan Company",
    "Senco Gold": "Senco Gold",
    "PN Gadgil": "P N Gadgil Jewellers",
    "Amara Raja": "Amara Raja Energy",
    "Exide": "Exide Industries",
    "Olectra": "Olectra Greentech",
    "Tips Industries": "Tips Industries",
}

# Patterns to identify stock names in text
STOCK_PATTERNS = [
    # Companies with common suffixes
    r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Bank|Finance|Ltd|Limited|Industries|Pharma|Tech|Technologies|Networks|Systems|Retail|Power|Energy|Infra|Healthcare))\b',

    # All caps abbreviations (2-5 letters)
    r'\b([A-Z]{2,5})\b',

    # Title case company names (2-4 words)
    r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b',
]

# Financial metric patterns
METRIC_PATTERNS = {
    'PE': [
        r'P/?E\s*(?:ratio|multiple)?\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)',
        r'PE\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)',
        r'trading\s+at\s+(?:a\s+)?P/?E\s+(?:of\s+)?(\d+\.?\d*)',
    ],
    'ROE': [
        r'ROE\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
        r'return\s+on\s+equity\s*(?:of|:|-|=|is)?\s*(\d+\.?\d*)\s*%?',
    ],
    'ROA': [
        r'ROA\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
        r'return\s+on\s+assets?\s*(?:of|:|-|=|is)?\s*(\d+\.?\d*)\s*%?',
    ],
    'NIM': [
        r'NIM\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
        r'net\s+interest\s+margin\s*(?:of|:|-|=|is)?\s*(\d+\.?\d*)\s*%?',
    ],
    'EPS': [
        r'EPS\s*(?:of|:|-|=|is|at|around)?\s*(?:Rs\.?|INR|₹)?\s*~?\s*(\d+\.?\d*)',
        r'earnings\s+per\s+share\s*(?:of|:|-|=|is)?\s*(?:Rs\.?|INR|₹)?\s*(\d+\.?\d*)',
    ],
    'CAGR': [
        r'CAGR\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
    ],
    'NPA': [
        r'(?:Gross\s+)?NPA\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
        r'GNPA\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
    ],
    'NNPA': [
        r'(?:Net\s+)?NNPA\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
    ],
    'CASA': [
        r'CASA\s*(?:ratio)?\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
    ],
    'DIV_YIELD': [
        r'(?:dividend|div)\s*yield\s*(?:of|:|-|=|is|at|around)?\s*~?\s*(\d+\.?\d*)\s*%?',
    ],
    'MARKET_CAP': [
        r'(?:market\s*cap|mcap)\s*(?:of|:|-|=|is|at|around)?\s*(?:Rs\.?|INR|₹)?\s*~?\s*(\d+\.?\d*)\s*(?:cr|crore|bn|billion)?',
    ],
}

# Words to exclude from stock detection (common false positives)
EXCLUDE_WORDS = {
    'THE', 'AND', 'FOR', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HAD', 'HER', 'WAS', 'ONE',
    'OUR', 'OUT', 'DAY', 'GET', 'HAS', 'HIM', 'HIS', 'HOW', 'ITS', 'MAY', 'NEW', 'NOW',
    'OLD', 'SEE', 'WAY', 'WHO', 'BOY', 'DID', 'MAN', 'IPO', 'AGM', 'CEO', 'CFO', 'COO',
    'FY16', 'FY17', 'FY18', 'FY19', 'FY20', 'FY21', 'FY22', 'FY23', 'FY24', 'FY25',
    'Q1', 'Q2', 'Q3', 'Q4', 'YOY', 'QOQ', 'MOM', 'PAT', 'PBT', 'EBITDA', 'EBIT',
    'INR', 'USD', 'EUR', 'GBP', 'RBI', 'SEBI', 'USA', 'IMF', 'GDP', 'CPI', 'WPI',
    'AUM', 'NAV', 'SIP', 'LTV', 'EMI', 'PDF', 'URL', 'FAQ', 'ETC', 'VIA', 'PER',
    'PRO', 'CON', 'BUY', 'SELL', 'HOLD', 'LONG', 'SHORT', 'CALL', 'PUT',
}


class EntityExtractor:
    """Extract stock names and financial metrics from text"""

    def __init__(self):
        self.stock_aliases = STOCK_ALIASES
        self.exclude_words = EXCLUDE_WORDS

        # Build reverse lookup for aliases
        self.alias_lookup = {}
        for alias, canonical in self.stock_aliases.items():
            self.alias_lookup[alias.lower()] = canonical
            self.alias_lookup[canonical.lower()] = canonical

    def extract_stocks(self, text: str, topic_title: str = "") -> List[Dict]:
        """
        Extract stock names from text

        Returns list of dicts with:
        - name: canonical stock name
        - matched: what was actually matched in text
        - context: sentence containing the match
        """
        results = []
        seen = set()

        # Combine topic title with text for better context
        full_text = f"{topic_title} {text}"

        # First, check for known aliases (most reliable)
        for alias, canonical in self.stock_aliases.items():
            pattern = r'\b' + re.escape(alias) + r'\b'
            matches = re.finditer(pattern, full_text, re.IGNORECASE)

            for match in matches:
                if canonical.lower() not in seen:
                    context = self._get_context(full_text, match.start(), match.end())
                    results.append({
                        'name': canonical,
                        'matched': match.group(),
                        'context': context
                    })
                    seen.add(canonical.lower())

        # Then look for pattern matches (less reliable, more false positives)
        for pattern in STOCK_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                matched_text = match.group(1) if match.groups() else match.group()

                # Skip if too short or in exclude list
                if len(matched_text) < 3:
                    continue
                if matched_text.upper() in self.exclude_words:
                    continue

                # Check if it's a known alias
                canonical = self.alias_lookup.get(matched_text.lower())
                if canonical and canonical.lower() not in seen:
                    context = self._get_context(text, match.start(), match.end())
                    results.append({
                        'name': canonical,
                        'matched': matched_text,
                        'context': context
                    })
                    seen.add(canonical.lower())

        return results

    def extract_financials(self, text: str) -> List[Dict]:
        """
        Extract financial metrics from text

        Returns list of dicts with:
        - metric: metric name (PE, ROE, etc.)
        - value: extracted value
        - raw_match: original matched text
        """
        results = []

        for metric, patterns in METRIC_PATTERNS.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    value = match.group(1) if match.groups() else match.group()

                    # Basic validation
                    try:
                        num_value = float(value)
                        # Sanity checks
                        if metric == 'PE' and (num_value < 0 or num_value > 500):
                            continue
                        if metric in ['ROE', 'ROA', 'NIM', 'CAGR', 'NPA', 'NNPA', 'CASA', 'DIV_YIELD']:
                            if num_value < 0 or num_value > 100:
                                continue
                    except ValueError:
                        continue

                    results.append({
                        'metric': metric,
                        'value': value,
                        'raw_match': match.group()
                    })

        return results

    def extract_all(self, text: str, topic_title: str = "") -> Dict:
        """Extract both stocks and financials"""
        return {
            'stocks': self.extract_stocks(text, topic_title),
            'financials': self.extract_financials(text)
        }

    def _get_context(self, text: str, start: int, end: int, window: int = 150) -> str:
        """Get context around a match"""
        context_start = max(0, start - window)
        context_end = min(len(text), end + window)

        context = text[context_start:context_end]

        # Clean up
        context = ' '.join(context.split())

        # Add ellipsis if truncated
        if context_start > 0:
            context = '...' + context
        if context_end < len(text):
            context = context + '...'

        return context


if __name__ == "__main__":
    # Test the extractor
    extractor = EntityExtractor()

    test_texts = [
        "IDFC First Bank is trading at a PE of 15 with ROE of 12%",
        "I think Manappuram Finance has a good dividend yield of 4.5%",
        "DMart or Avenue Supermarts has shown CAGR of 25% over last 5 years",
        "BSE and NSE are duopoly businesses with high margins",
    ]

    for text in test_texts:
        print(f"\nText: {text}")
        result = extractor.extract_all(text)
        print(f"Stocks: {[s['name'] for s in result['stocks']]}")
        print(f"Financials: {result['financials']}")
