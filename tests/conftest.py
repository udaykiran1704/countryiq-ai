import pytest


@pytest.fixture
def germany_api_response():
    return [{
        "name": {"common": "Germany", "official": "Federal Republic of Germany"},
        "capital": ["Berlin"],
        "population": 83240525,
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "region": "Europe",
        "subregion": "Western Europe",
        "languages": {"deu": "German"},
        "cca3": "DEU",
        "flag": "🇩🇪",
        "flags": {"png": "https://flagcdn.com/w320/de.png"},
    }]


@pytest.fixture
def japan_api_response():
    return [{
        "name": {"common": "Japan", "official": "Japan"},
        "capital": ["Tokyo"],
        "population": 125836021,
        "currencies": {"JPY": {"name": "Japanese yen", "symbol": "¥"}},
        "region": "Asia",
        "subregion": "Eastern Asia",
        "languages": {"jpn": "Japanese"},
        "cca3": "JPN",
        "flag": "🇯🇵",
        "flags": {"png": "https://flagcdn.com/w320/jp.png"},
    }]


@pytest.fixture
def brazil_api_response():
    return [{
        "name": {"common": "Brazil", "official": "Federative Republic of Brazil"},
        "capital": ["Brasília"],
        "population": 212559417,
        "currencies": {"BRL": {"name": "Brazilian real", "symbol": "R$"}},
        "region": "Americas",
        "subregion": "South America",
        "languages": {"por": "Portuguese"},
        "cca3": "BRA",
        "flag": "🇧🇷",
        "flags": {"png": "https://flagcdn.com/w320/br.png"},
    }]


@pytest.fixture
def india_api_response():
    return [{
        "name": {"common": "India", "official": "Republic of India"},
        "capital": ["New Delhi"],
        "population": 1380004385,
        "currencies": {"INR": {"name": "Indian rupee", "symbol": "₹"}},
        "region": "Asia",
        "subregion": "Southern Asia",
        "languages": {"eng": "English", "hin": "Hindi"},
        "cca3": "IND",
        "flag": "🇮🇳",
        "flags": {"png": "https://flagcdn.com/w320/in.png"},
    }]


@pytest.fixture
def congo_ambiguous_response():
    return [
        {
            "name": {"common": "DR Congo", "official": "Democratic Republic of the Congo"},
            "capital": ["Kinshasa"],
            "population": 89561403,
            "currencies": {"CDF": {"name": "Congolese franc"}},
            "region": "Africa",
            "subregion": "Middle Africa",
            "languages": {"fra": "French"},
            "cca3": "COD",
            "flag": "🇨🇩",
            "flags": {"png": "https://flagcdn.com/w320/cd.png"},
        },
        {
            "name": {"common": "Republic of the Congo", "official": "Republic of the Congo"},
            "capital": ["Brazzaville"],
            "population": 5518087,
            "currencies": {"XAF": {"name": "Central African CFA franc"}},
            "region": "Africa",
            "subregion": "Middle Africa",
            "languages": {"fra": "French"},
            "cca3": "COG",
            "flag": "🇨🇬",
            "flags": {"png": "https://flagcdn.com/w320/cg.png"},
        },
    ]


@pytest.fixture
def partial_data_response():
    return [{
        "name": {"common": "TestCountry"},
        "capital": [],
        "population": None,
        "currencies": {},
        "region": "Unknown",
        "languages": {},
        "cca3": "TST",
    }]
