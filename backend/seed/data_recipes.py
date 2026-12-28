"""Công thức món ăn (phần của Như)"""

RECIPES = [
    {
        "name": "Lẩu nấm thập cẩm", "cook_time": 35, "servings": 4, "image": "lau_nam.jpg",
        "mushrooms": ["Combo lẩu nấm", "Nấm hương tươi", "Nấm kim châm", "Nấm đùi gà", "Nấm thủy tiên nâu",
                      "Nấm hải sản", "Nấm rơm"],
        "ingredients": "800g nấm các loại\n1 hộp đậu hũ\n1/2 bắp cải thảo\n1 trái bắp, 1 củ cà rốt\n"
                       "2 lít nước dùng rau củ\nGừng, hành tím, nước tương",
        "steps": "Hầm bắp, cà rốt và gừng 20 phút lấy nước dùng.\nCho nấm hương, nấm đùi gà vào trước, nấu 5 phút.\n"
                 "Thêm các loại nấm còn lại, nấu sôi ít nhất 5 phút cho chín kỹ.\nNhúng đậu hũ, cải thảo và ăn nóng cùng bún.",
    },
    {
        "name": "Nấm bào ngư xào rau cải", "cook_time": 15, "servings": 2, "image": "dish_plate.jpg",
        "mushrooms": ["Nấm bào ngư trắng", "Nấm bào ngư xám"],
        "ingredients": "300g nấm bào ngư\n200g rau cải\n3 tép tỏi\n1 muỗng dầu hào chay\nTiêu, dầu ăn",
        "steps": "Xé nấm, rửa nhanh rồi vắt ráo.\nPhi thơm tỏi, xào nấm lửa lớn 4 phút.\n"
                 "Cho rau cải và dầu hào vào, đảo thêm 2 phút.\nRắc tiêu, dùng với cơm nóng.",
    },
    {
        "name": "Canh nấm thịt bằm", "cook_time": 20, "servings": 3, "image": "lau.jpg",
        "mushrooms": ["Nấm bào ngư trắng", "Nấm rơm", "Nấm bào ngư xám", "Nấm hải sản"],
        "ingredients": "250g nấm\n150g thịt bằm\n1 lít nước\nHành lá, ngò\nNước mắm, tiêu",
        "steps": "Ướp thịt với chút nước mắm và tiêu 10 phút.\nĐun sôi nước, thả thịt viên nhỏ, vớt bọt.\n"
                 "Cho nấm vào nấu 5 phút, nêm vừa ăn.\nThêm hành ngò rồi tắt bếp.",
    },
    {
        "name": "Nấm bào ngư chiên giòn", "cook_time": 25, "servings": 2, "image": "dish_pan.jpg",
        "mushrooms": ["Nấm bào ngư trắng", "Nấm bào ngư hồng", "Nấm bào ngư xám"],
        "ingredients": "300g nấm bào ngư\n100g bột chiên giòn\n1 trứng gà\nMuối, tiêu, dầu ăn",
        "steps": "Xé nấm, chần nước sôi 1 phút rồi vắt thật ráo.\nNhúng trứng, lăn bột.\n"
                 "Chiên lửa vừa đến khi vàng giòn.\nĐể ráo dầu, chấm tương ớt.",
    },
    {
        "name": "Nấm xào bơ tỏi", "cook_time": 15, "servings": 2, "image": "nuong.jpg",
        "mushrooms": ["Nấm mỡ trắng", "Nấm hương tươi", "Nấm đùi gà", "Nấm thủy tiên nâu", "Nấm bào ngư hồng"],
        "ingredients": "300g nấm\n30g bơ\n4 tép tỏi\nRau mùi\nMuối, tiêu",
        "steps": "Cắt nấm miếng vừa ăn.\nÁp chảo nấm không dầu đến khi ráo nước.\n"
                 "Cho bơ và tỏi băm vào, đảo 3 phút cho vàng thơm.\nNêm muối tiêu, rắc rau mùi.",
    },
    {
        "name": "Cơm nấm kiểu Ý", "cook_time": 30, "servings": 2, "image": "risotto.jpg",
        "mushrooms": ["Nấm hương tươi", "Nấm mỡ trắng"],
        "ingredients": "200g gạo hạt tròn\n200g nấm hương và nấm mỡ\n1/2 củ hành tây\n700ml nước dùng\n"
                       "40g phô mai bào\nBơ, rau thơm",
        "steps": "Xào hành tây với bơ, cho nấm vào xào chín.\nThêm gạo, đảo 2 phút.\n"
                 "Chan nước dùng từng chút, khuấy đều 18–20 phút.\nTắt bếp, trộn phô mai và rau thơm.",
    },
    {
        "name": "Bò cuốn nấm kim châm", "cook_time": 25, "servings": 3, "image": "kimcham.jpg",
        "mushrooms": ["Nấm kim châm"],
        "ingredients": "200g nấm kim châm\n300g thịt bò thái mỏng\n2 muỗng nước tương\n1 muỗng mật ong\nTỏi, mè rang",
        "steps": "Cắt gốc nấm, chia thành bó nhỏ.\nCuốn thịt bò quanh từng bó nấm.\n"
                 "Áp chảo 6–8 phút, trở đều cho nấm chín kỹ.\nRưới nước tương và mật ong, đun sệt, rắc mè.",
    },
    {
        "name": "Nấm rơm kho tiêu", "cook_time": 25, "servings": 3, "image": "rom.jpg",
        "mushrooms": ["Nấm rơm"],
        "ingredients": "400g nấm rơm\n1 miếng đậu hũ chiên\n3 muỗng nước tương\n1 muỗng đường\nTiêu xanh, hành boa rô",
        "steps": "Ngâm nấm nước muối loãng 5 phút, rửa sạch.\nPhi thơm boa rô, cho nấm vào đảo săn.\n"
                 "Thêm nước tương, đường và nửa chén nước.\nKho lửa nhỏ 15 phút đến khi sánh, rắc tiêu.",
    },
    {
        "name": "Gỏi mộc nhĩ dưa leo", "cook_time": 20, "servings": 2, "image": "meo_ngam.jpg",
        "mushrooms": ["Mộc nhĩ đen khô", "Nấm tuyết khô"],
        "ingredients": "30g mộc nhĩ khô\n1 trái dưa leo\n1/2 củ cà rốt\nNước mắm hoặc nước tương, chanh, đường, tỏi ớt",
        "steps": "Ngâm mộc nhĩ 20 phút, rửa sạch rồi luộc 3 phút.\nThái sợi dưa leo và cà rốt.\n"
                 "Pha nước trộn chua ngọt.\nTrộn đều, để ngấm 5 phút rồi dùng.",
    },
    {
        "name": "Chè nấm tuyết hạt sen", "cook_time": 60, "servings": 4, "image": "tuyet.jpg",
        "mushrooms": ["Nấm tuyết khô"],
        "ingredients": "20g nấm tuyết khô\n100g hạt sen\n8 trái táo đỏ\n80g đường phèn",
        "steps": "Ngâm nấm tuyết 30 phút, cắt gốc, xé nhỏ.\nTrong lúc ngâm, ninh hạt sen 25 phút cho mềm.\n"
                 "Cho nấm tuyết và táo đỏ vào nấu thêm 15 phút.\nThêm đường phèn, dùng nóng hoặc lạnh.",
    },
    {
        "name": "Nước linh chi táo đỏ", "cook_time": 35, "servings": 4, "image": "linhchi.jpg",
        "mushrooms": ["Nấm linh chi khô"],
        "ingredients": "10g linh chi khô cắt lát\n6 trái táo đỏ\n1 lít nước\nMật ong tùy thích",
        "steps": "Rửa nhanh linh chi và táo đỏ.\nĐun sôi rồi nấu lửa nhỏ 30 phút.\n"
                 "Chắt lấy nước, bỏ xác nấm.\nĐể bớt nóng rồi pha mật ong.",
    },
]
