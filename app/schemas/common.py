# PostgreSQL text values cannot contain the NUL character.
NO_NUL_PATTERN = r"^[^\x00]*$"
