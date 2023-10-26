from openpyxl import Workbook

# xlsxwriter is a faster, write-only alternative
wb = Workbook()


def write_row(LIST, SHEET, FILENAME, ROW_INDX):
    """
    INPUT:
        LIST:     list
        SHEET:    string
        FILENAME: string
        ROW_INDX: int
    Take list and write it to cells
    """
    # 1 based index
    col = 1
    if SHEET not in wb.sheetnames:
        if "Sheet" in wb.sheetnames:
            wb["Sheet"].title = SHEET
        else:
            wb.create_sheet(SHEET)
    active_ws = wb[SHEET]
    for i in range(len(LIST)):
        # i = 0 on first run
        active_ws.cell(ROW_INDX, col + i).value = LIST[i]

    try:
        wb.save(FILENAME + ".xlsx")
    except PermissionError:
        print("Please close the Excel File and try again.")
        quit()
