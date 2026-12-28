"""Sản phẩm bày bán (phần của Như)"""

PRODUCTS = [
    {
        "code": "KC01", "name": "Nấm kim châm", "mushroom": "Nấm kim châm", "category": "TUOI",
        "summary": "Giòn ngọt, hợp lẩu và nướng", "image": "kimcham.jpg",
        "gallery": ["lau_kimcham.jpg"],
        "packs": [(150, 19_000, None, 40), (300, 35_000, None, 25)], "days": 7,
    },
    {
        "code": "NH01", "name": "Nấm hương tươi", "mushroom": "Nấm hương tươi", "category": "TUOI",
        "summary": "Mũ dày, thơm đậm", "image": "huong.jpg", "gallery": ["huong_ro.jpg", "farm.jpg"],
        "packs": [(200, 45_000, None, 9), (500, 105_000, None, 18)], "days": 7,
    },
    {
        "code": "DG01", "name": "Nấm đùi gà", "mushroom": "Nấm đùi gà", "category": "TUOI",
        "summary": "Thân chắc, dai như thịt", "image": "duiga.jpg", "gallery": ["duiga_den.jpg"],
        "packs": [(250, 32_000, None, 36), (500, 60_000, None, 24)], "days": 10,
    },
    {
        "code": "BN01", "name": "Nấm bào ngư trắng", "mushroom": "Nấm bào ngư trắng", "category": "TUOI",
        "summary": "Mềm ngọt, nấu canh rất ngon", "image": "baongu_trang.jpg",
        "gallery": ["baongu.jpg", "baongu_hop.jpg", "dish_plate.jpg"],
        "packs": [(200, 25_000, None, 50), (500, 55_000, 62_000, 48), (1000, 100_000, None, 20)], "days": 5,
    },
    {
        "code": "TT01", "name": "Nấm thủy tiên nâu", "mushroom": "Nấm thủy tiên nâu", "category": "TUOI",
        "summary": "Vị bùi, giòn sần sật", "image": "thuytien.jpg", "gallery": ["thuytien_cum.jpg"],
        "packs": [(150, 29_000, None, 15), (300, 54_000, None, 0)], "days": 7,
    },
    {
        "code": "NM01", "name": "Nấm mỡ trắng", "mushroom": "Nấm mỡ trắng", "category": "TUOI",
        "summary": "Hợp súp kem, sốt, nướng", "image": "mo_bat.jpg", "gallery": ["mo.jpg", "mo_ro.jpg"],
        "packs": [(200, 35_000, None, 22), (500, 82_000, None, 14)], "days": 2,
    },
    {
        "code": "BN02", "name": "Nấm bào ngư hồng", "mushroom": "Nấm bào ngư hồng", "category": "TUOI",
        "summary": "Màu đẹp, vị ngọt nhẹ", "image": "baongu_hong.jpg", "gallery": [],
        "packs": [(200, 39_000, None, 6)], "days": 3,
    },
    {
        "code": "MN01", "name": "Mộc nhĩ đen khô", "mushroom": "Mộc nhĩ đen khô", "category": "KHO",
        "summary": "Giòn, hợp gỏi và chả giò", "image": "meo.jpg", "gallery": ["meo_ngam.jpg"],
        "packs": [(100, 42_000, None, 60), (250, 98_000, None, 30)], "days": 300,
    },
    {
        "code": "NR01", "name": "Nấm rơm", "mushroom": "Nấm rơm", "category": "TUOI",
        "summary": "Vị miền Tây, hợp món kho tiêu", "image": "rom.jpg", "gallery": [],
        "packs": [(200, 22_000, None, 35), (500, 50_000, None, 30)], "days": 3,
    },
    {
        "code": "BN03", "name": "Nấm bào ngư xám", "mushroom": "Nấm bào ngư xám", "category": "TUOI",
        "summary": "Dai, thơm, hợp xào sả ớt", "image": "baongu_xam.jpg", "gallery": ["stirfry.jpg"],
        "packs": [(200, 23_000, None, 40), (500, 52_000, None, 26)], "days": 5,
    },
    {
        "code": "NT01", "name": "Nấm tuyết khô", "mushroom": "Nấm tuyết khô", "category": "KHO",
        "summary": "Nấu chè, nấu canh thanh mát", "image": "tuyet.jpg", "gallery": [],
        "packs": [(100, 48_000, None, 28)], "days": 300,
    },
    {
        "code": "LC01", "name": "Nấm linh chi khô", "mushroom": "Nấm linh chi khô", "category": "KHO",
        "summary": "Nấu nước uống, vị đắng nhẹ", "image": "linhchi.jpg", "gallery": [],
        "packs": [(100, 85_000, None, 24), (250, 199_000, None, 12)], "days": 360,
    },
    {
        # Cố ý để hết hàng: minh họa việc chatbot gợi ý sản phẩm thay thế
        "code": "HS01", "name": "Nấm hải sản", "mushroom": "Nấm hải sản", "category": "TUOI",
        "summary": "Thân trắng, giòn và ngọt", "image": "haisan.jpg", "gallery": [],
        "packs": [(150, 27_000, None, 0)], "days": 7,
    },
    {
        "code": "CB01", "name": "Combo lẩu nấm 6 loại", "mushroom": "Combo lẩu nấm", "category": "COMBO",
        "summary": "Đủ nồi lẩu cho 4 người", "image": "lau_nguyenlieu.jpg", "gallery": ["lau_nam.jpg", "lau.jpg"],
        "packs": [(1200, 129_000, 152_000, 20)], "days": 4,
    },
]
