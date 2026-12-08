"""Fetch publications from Google Scholar and generate pub.bib for the CV."""

from pybtex.database import BibliographyData, Entry
from scholarly import scholarly
from tqdm import tqdm

# Selected publications with co-first author indices
SELECTED_PUBS = {
    "hou2026functional": [],
    "hou2026functionally": [],
    "hou2024calibrated": [],
    "heffel2024temporally": [1, 2, 3, 4, 5],
    "hou2024admix-kit": [],
    "hou2023causal": [],
    "ding2023polygenic": [],
    "zhang2022polygenic": [1, 2],
    "ding2022large": [1, 2],
    "burch2022partitioning": [1, 2],
    "hou2021on": [],
    "hou2019accurate": [1, 2],
}


SCHOLAR_ID = "IURWCt4AAAAJ"


def setup_proxy():
    from scholarly import ProxyGenerator
    pg = ProxyGenerator()
    pg.FreeProxies()
    scholarly.use_proxy(pg)


def fetch_publications():
    setup_proxy()
    author = scholarly.search_author_id(SCHOLAR_ID, filled=True)
    return [scholarly.fill(pub) for pub in tqdm(author["publications"])]


def build_bib_dict(complete_pubs):
    bib_dict = {}
    for pub in complete_pubs:
        bib = pub["bib"].copy()
        authors = [a.strip() for a in bib["author"].split(" and ")]

        # Find author index, handling abbreviated names (e.g. "K Hou")
        idx = None
        for i, a in enumerate(authors):
            if a == "Kangcheng Hou" or a == "K Hou":
                idx = i + 1
                break
        if idx is None:
            print(f"Skipping (author not found): {bib['title']}")
            continue
        author_annot = {idx: ["highlight"]}

        name = (
            authors[0].split(" ")[-1].lower()
            + str(bib["pub_year"])
            + bib["title"].split(" ")[0].lower().strip(":")
        )

        if "journal" in bib:
            journal = bib["journal"]
        elif "conference" in bib:
            journal = bib["conference"]
        else:
            raise NotImplementedError(f"No journal/conference for {name}")

        # Normalize journal names
        if journal == "Nature genetics":
            journal = "Nature Genetics"
        elif journal == "Advances in Neural Information Processing Systems 2019":
            journal = "Advances in Neural Information Processing Systems"

        if name in bib_dict:
            raise ValueError(f"Duplicate entry: {name}")

        bib_dict[name] = {
            "author": bib["author"],
            "title": bib["title"],
            "journal": journal,
            "year": str(bib["pub_year"]),
        }

        if name in SELECTED_PUBS:
            bib_dict[name]["keywords"] = "selected"
            for i in SELECTED_PUBS[name]:
                if i not in author_annot:
                    author_annot[i] = ["first"]
                else:
                    author_annot[i].append("first")

        author_annot_str = ";".join(
            f"{k}={','.join(v)}" for k, v in author_annot.items()
        )
        bib_dict[name]["author+an"] = author_annot_str

    # Sort by year descending
    bib_dict = dict(
        sorted(bib_dict.items(), key=lambda item: item[1]["year"], reverse=True)
    )

    # Selected first, then the rest
    d1 = {k: bib_dict[k] for k in SELECTED_PUBS if k in bib_dict}
    d2 = {k: bib_dict[k] for k in bib_dict if k not in SELECTED_PUBS}
    return {**d1, **d2}


def write_bib(bib_dict, output_path="pub.bib"):
    bib_data = BibliographyData()
    for key, entry_data in bib_dict.items():
        bib_data.add_entry(key, Entry("article", fields=entry_data))
    bib_data.to_file(output_path, bib_format="bibtex")
    print(f"Wrote {len(bib_dict)} entries to {output_path}")


if __name__ == "__main__":
    pubs = fetch_publications()
    bib_dict = build_bib_dict(pubs)
    write_bib(bib_dict)
