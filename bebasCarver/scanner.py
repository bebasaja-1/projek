def scan(data, signatures):
    hits = []
    for sig in signatures:
        for header in sig.headers:
            pos = data.find(header)
            while pos != -1:
                hits.append((pos, sig))
                pos = data.find(header, pos + 1)
    hits.sort(key=lambda hit: hit[0])
    return hits
