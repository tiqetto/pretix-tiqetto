"""Constants."""

VENEZUELA_BANKS = [
    ("0102", "Banco de Venezuela"),
    ("0104", "Venezolano de Credito"),
    ("0105", "Banco Mercantil"),
    ("0108", "BBVA Provincial"),
    ("0114", "Bancaribe"),
    ("0115", "Banco Exterior"),
    ("0128", "Banco Caroni"),
    ("0134", "Banesco"),
    ("0137", "Banco Sofitasa"),
    ("0138", "Banco Plaza"),
    ("0146", "Bangente"),
    ("0151", "BFC Banco Fondo Común"),
    ("0156", "100% Banco"),
    ("0157", "DELSUR Banco Universal"),
    ("0163", "Banco del Tesoro"),
    ("0168", "Bancrecer"),
    ("0169", "R4"),
    ("0171", "Banco Activo"),
    ("0172", "Bancamiga"),
    ("0174", "Banplus"),
    ("0175", "Banco Digital de los Trabajadores"),
    ("0177", "BanFANB"),
    ("0191", "Banco Nacional de Crédito (BNC)"),
    ("0601", "Instituto Municipal de Crédito Popular"),
]

VENEZUELA_BANK_CHOICES = [(code, f"{code} - {name}") for code, name in VENEZUELA_BANKS]
