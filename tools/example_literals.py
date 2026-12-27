def literals(gut, function='main'):
    """List numeric literals with their --literal indexes and addresses."""
    pseudocode = gut.decompile(function)['Pseudocode']['text']
    # Span offsets count UTF-8 bytes, so slice the encoded text.
    source = pseudocode['text'].encode('utf-8')
    numbers = (span for span in pseudocode['spans'] if span['ink'] == 'Number')

    print('index\taddress\tliteral')
    for index, span in enumerate(numbers, start=1):
        literal = source[span['from']:span['to']].decode('utf-8')
        print(index, span.get('at') or '-', literal, sep='\t')
