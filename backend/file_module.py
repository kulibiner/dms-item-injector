def open_template(filename:str):
    """
    Open file template

    Args:
        filename: filename with full extension
    
    Returns:
        file content

    Raises:
    """

    filePath = f"../template/{filename}"
    with open(filePath, "r", encoding="utf-8") as file:
        return file.read()