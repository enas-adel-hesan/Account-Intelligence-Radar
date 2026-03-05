from constants.search_fileds import DEFAULT_FIELDS


def select_fields_from_user():
    """
    Display available fields and allow the user to select which ones to extract.
    """

    print("\nSelect fields to extract:\n")

    for idx, field in enumerate(DEFAULT_FIELDS, start=1):
        print(f"{idx}. {field}")

    user_input = input(
        "\nEnter numbers of fields to extract (comma-separated, e.g., 1,3,5): "
    )

    try:
        selected_indexes = [int(x.strip()) - 1 for x in user_input.split(",")]

        selected_indexes = [
            i for i in selected_indexes if 0 <= i < len(DEFAULT_FIELDS)
        ]

        fields_to_extract = [DEFAULT_FIELDS[i] for i in selected_indexes]

        if not fields_to_extract:
            raise ValueError()

    except Exception:
        print("⚠️ Invalid input. Using all fields by default.")
        fields_to_extract = DEFAULT_FIELDS

    print("\nFields selected:", fields_to_extract)

    return fields_to_extract