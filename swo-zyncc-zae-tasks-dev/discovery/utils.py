# %%
def has_utf8_encoding_error(text):
    try:
        text.encode('utf-8')
    except UnicodeEncodeError as error:
        return error


def escape_unencodable_character(text, character):
    return text.replace(character, character.encode('unicode-escape').decode('utf-8'))
