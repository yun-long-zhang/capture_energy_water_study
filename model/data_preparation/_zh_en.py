# -*- coding: utf-8 -*-
"""English names for the Chinese values of the input workbook (used by 44_prepare_inputs.py).

PLACES  provinces, prefectures, regions and grid areas: pinyin, with conventional English
        names (Inner Mongolia, Ordos, Urumqi, ...); places that share a pinyin carry the province.
TERMS   category values and free text.
The workbook stores the English value and, in its sheet 'value_names', the original value;
_r2_config.read_input restores the original so that the code is unchanged.
"""

PLACES = {'七台河': 'Qitaihe',
 '七台河市': 'Qitaihe',
 '万宁': 'Wanning',
 '三亚': 'Sanya',
 '三明': 'Sanming',
 '三明市': 'Sanming',
 '三沙': 'Sansha',
 '三门峡': 'Sanmenxia',
 '三门峡市': 'Sanmenxia',
 '上海': 'Shanghai',
 '上海市': 'Shanghai',
 '上饶': 'Shangrao',
 '上饶市': 'Shangrao',
 '东北': 'Northeast China',
 '东南': 'Southeast China',
 '东方': 'Dongfang',
 '东方市': 'Dongfang',
 '东莞': 'Dongguan',
 '东莞市': 'Dongguan',
 '东营': 'Dongying',
 '东营市': 'Dongying',
 '中卫': 'Zhongwei',
 '中卫市': 'Zhongwei',
 '中山': 'Zhongshan',
 '中山市': 'Zhongshan',
 '中部': 'Central China',
 '临夏': 'Linxia',
 '临汾': 'Linfen',
 '临汾市': 'Linfen',
 '临沂': 'Linyi',
 '临沂市': 'Linyi',
 '临沧': 'Lincang',
 '临沧市': 'Lincang',
 '临高': 'Lingao',
 '临高县': 'Lingao County',
 '丹东': 'Dandong',
 '丹东市': 'Dandong',
 '丽水': 'Lishui',
 '丽水市': 'Lishui',
 '丽江': 'Lijiang',
 '丽江市': 'Lijiang',
 '乌兰察布': 'Ulanqab',
 '乌兰察布市': 'Ulanqab',
 '乌海': 'Wuhai',
 '乌海市': 'Wuhai',
 '乌鲁木齐': 'Urumqi',
 '乌鲁木齐市': 'Urumqi',
 '乐东': 'Ledong',
 '乐东黎族自治县': 'Ledong Li Autonomous County',
 '乐山': 'Leshan',
 '乐山市': 'Leshan',
 '九江': 'Jiujiang',
 '九江市': 'Jiujiang',
 '云南': 'Yunnan',
 '云浮': 'Yunfu',
 '云浮市': 'Yunfu',
 '五家渠': 'Wujiaqu',
 '五家渠市': 'Wujiaqu',
 '五指山': 'Wuzhishan',
 '亳州': 'Bozhou',
 '亳州市': 'Bozhou',
 '仙桃': 'Xiantao',
 '伊春': 'Yichun (Heilongjiang)',
 '伊春市': 'Yichun (Heilongjiang)',
 '伊犁': 'Ili',
 '伊犁哈萨克自治州': 'Ili Kazakh Autonomous Prefecture',
 '佛山': 'Foshan',
 '佛山市': 'Foshan',
 '佳木斯': 'Jiamusi',
 '佳木斯市': 'Jiamusi',
 '保亭': 'Baoting',
 '保亭黎族苗族自治县': 'Baoting Li and Miao Autonomous County',
 '保定': 'Baoding',
 '保定市': 'Baoding',
 '保山': 'Baoshan',
 '保山市': 'Baoshan',
 '信阳': 'Xinyang',
 '信阳市': 'Xinyang',
 '儋州': 'Danzhou',
 '儋州市': 'Danzhou',
 '克孜': 'Kizilsu',
 '克拉玛依': 'Karamay',
 '克拉玛依市': 'Karamay',
 '六安': "Lu'an",
 '六安市': "Lu'an",
 '六盘水': 'Liupanshui',
 '六盘水市': 'Liupanshui',
 '兰州': 'Lanzhou',
 '兰州市': 'Lanzhou',
 '兴安盟': 'Hinggan League',
 '冀北电网': 'North Hebei grid area',
 '内江': 'Neijiang',
 '内江市': 'Neijiang',
 '内蒙古': 'Inner Mongolia',
 '凉山': 'Liangshan',
 '包头': 'Baotou',
 '包头市': 'Baotou',
 '北京': 'Beijing',
 '北京市': 'Beijing',
 '北屯': 'Beitun',
 '北屯市': 'Beitun',
 '北海': 'Beihai',
 '北海市': 'Beihai',
 '十堰': 'Shiyan',
 '十堰市': 'Shiyan',
 '华北': 'North China',
 '南京': 'Nanjing',
 '南京市': 'Nanjing',
 '南充': 'Nanchong',
 '南充市': 'Nanchong',
 '南宁': 'Nanning',
 '南宁市': 'Nanning',
 '南平': 'Nanping',
 '南平市': 'Nanping',
 '南方': 'South China',
 '南昌': 'Nanchang',
 '南昌市': 'Nanchang',
 '南通': 'Nantong',
 '南通市': 'Nantong',
 '南阳': 'Nanyang',
 '南阳市': 'Nanyang',
 '博尔塔拉': 'Bortala',
 '博尔塔拉蒙古自治州': 'Bortala Mongol Autonomous Prefecture',
 '厦门': 'Xiamen',
 '厦门市': 'Xiamen',
 '双河': 'Shuanghe',
 '双河市': 'Shuanghe',
 '双鸭山': 'Shuangyashan',
 '双鸭山市': 'Shuangyashan',
 '可克达拉': 'Kokdala',
 '台州': 'Taizhou (Zhejiang)',
 '台州市': 'Taizhou (Zhejiang)',
 '台湾': 'Taiwan',
 '合肥': 'Hefei',
 '合肥市': 'Hefei',
 '吉安': "Ji'an",
 '吉安市': "Ji'an",
 '吉林': 'Jilin',
 '吉林市': 'Jilin',
 '吐鲁番': 'Turpan',
 '吐鲁番市': 'Turpan',
 '吕梁': 'Lüliang',
 '吕梁市': 'Lüliang',
 '吴忠': 'Wuzhong',
 '吴忠市': 'Wuzhong',
 '周口': 'Zhoukou',
 '周口市': 'Zhoukou',
 '呼伦贝尔': 'Hulunbuir',
 '呼伦贝尔市': 'Hulunbuir',
 '呼和浩特': 'Hohhot',
 '呼和浩特市': 'Hohhot',
 '和田': 'Hotan',
 '和田地区': 'Hotan Prefecture',
 '咸宁': 'Xianning',
 '咸宁市': 'Xianning',
 '咸阳': 'Xianyang',
 '咸阳市': 'Xianyang',
 '哈密': 'Hami',
 '哈密市': 'Hami',
 '哈尔滨': 'Harbin',
 '哈尔滨市': 'Harbin',
 '唐山': 'Tangshan',
 '唐山市': 'Tangshan',
 '商丘': 'Shangqiu',
 '商丘市': 'Shangqiu',
 '商洛': 'Shangluo',
 '商洛市': 'Shangluo',
 '喀什': 'Kashgar',
 '喀什地区': 'Kashgar Prefecture',
 '嘉兴': 'Jiaxing',
 '嘉兴市': 'Jiaxing',
 '嘉峪关': 'Jiayuguan',
 '嘉峪关市': 'Jiayuguan',
 '四川': 'Sichuan',
 '四平': 'Siping',
 '四平市': 'Siping',
 '固原': 'Guyuan',
 '固原市': 'Guyuan',
 '图木舒克': 'Tumxuk',
 '图木舒克市': 'Tumxuk',
 '塔城': 'Tacheng',
 '塔城地区': 'Tacheng Prefecture',
 '大兴安岭': "Daxing'anling",
 '大兴安岭地区': "Daxing'anling Prefecture",
 '大同': 'Datong',
 '大同市': 'Datong',
 '大庆': 'Daqing',
 '大庆市': 'Daqing',
 '大理': 'Dali',
 '大理州': 'Dali Prefecture',
 '大理白族自治州': 'Dali Bai Autonomous Prefecture',
 '大连': 'Dalian',
 '大连市': 'Dalian',
 '天水': 'Tianshui',
 '天津': 'Tianjin',
 '天津市': 'Tianjin',
 '天门': 'Tianmen',
 '太原': 'Taiyuan',
 '太原市': 'Taiyuan',
 '威海': 'Weihai',
 '威海市': 'Weihai',
 '娄底': 'Loudi',
 '娄底市': 'Loudi',
 '孝感': 'Xiaogan',
 '孝感市': 'Xiaogan',
 '宁夏': 'Ningxia',
 '宁德': 'Ningde',
 '宁德市': 'Ningde',
 '宁波': 'Ningbo',
 '宁波市': 'Ningbo',
 '安庆': 'Anqing',
 '安庆市': 'Anqing',
 '安康': 'Ankang',
 '安徽': 'Anhui',
 '安徽独立': 'Anhui (independent)',
 '安徽统一': 'Anhui (unified)',
 '安阳': 'Anyang',
 '安阳市': 'Anyang',
 '安顺': 'Anshun',
 '安顺市': 'Anshun',
 '定安': "Ding'an",
 '定安县': "Ding'an County",
 '定西': 'Dingxi',
 '宜宾': 'Yibin',
 '宜宾市': 'Yibin',
 '宜昌': 'Yichang',
 '宜昌市': 'Yichang',
 '宜春': 'Yichun (Jiangxi)',
 '宜春市': 'Yichun (Jiangxi)',
 '宝鸡': 'Baoji',
 '宝鸡市': 'Baoji',
 '宣城': 'Xuancheng',
 '宣城市': 'Xuancheng',
 '宿州': 'Suzhou (Anhui)',
 '宿州市': 'Suzhou (Anhui)',
 '宿迁': 'Suqian',
 '宿迁市': 'Suqian',
 '屯昌': 'Tunchang',
 '屯昌县': 'Tunchang County',
 '山东': 'Shandong',
 '山西': 'Shanxi',
 '岳阳': 'Yueyang',
 '岳阳市': 'Yueyang',
 '崇左': 'Chongzuo',
 '崇左市': 'Chongzuo',
 '巴中': 'Bazhong',
 '巴彦淖尔': 'Bayannur',
 '巴彦淖尔市': 'Bayannur',
 '巴音郭楞': 'Bayingolin',
 '巴音郭楞蒙古自治州': 'Bayingolin Mongol Autonomous Prefecture',
 '常州': 'Changzhou',
 '常州市': 'Changzhou',
 '常德': 'Changde',
 '常德市': 'Changde',
 '平凉': 'Pingliang',
 '平凉市': 'Pingliang',
 '平顶山': 'Pingdingshan',
 '平顶山市': 'Pingdingshan',
 '广东': 'Guangdong',
 '广元': 'Guangyuan',
 '广元市': 'Guangyuan',
 '广安': "Guang'an",
 '广安市': "Guang'an",
 '广州': 'Guangzhou',
 '广州市': 'Guangzhou',
 '广西': 'Guangxi',
 '庆阳': 'Qingyang',
 '廊坊': 'Langfang',
 '廊坊市': 'Langfang',
 '延安': "Yan'an",
 '延安市': "Yan'an",
 '延边': 'Yanbian',
 '延边朝鲜族自治州': 'Yanbian Korean Autonomous Prefecture',
 '开封': 'Kaifeng',
 '开封市': 'Kaifeng',
 '张家口': 'Zhangjiakou',
 '张家口市': 'Zhangjiakou',
 '张家界': 'Zhangjiajie',
 '张家界市': 'Zhangjiajie',
 '张掖': 'Zhangye',
 '张掖市': 'Zhangye',
 '徐州': 'Xuzhou',
 '徐州市': 'Xuzhou',
 '德宏': 'Dehong',
 '德宏傣族景颇族自治州': 'Dehong Dai and Jingpo Autonomous Prefecture',
 '德宏州': 'Dehong Prefecture',
 '德州': 'Dezhou',
 '德州市': 'Dezhou',
 '德阳': 'Deyang',
 '德阳市': 'Deyang',
 '忻州': 'Xinzhou',
 '忻州市': 'Xinzhou',
 '怀化': 'Huaihua',
 '怒江': 'Nujiang',
 '怒江傈僳族自治州': 'Nujiang Lisu Autonomous Prefecture',
 '怒江州': 'Nujiang Prefecture',
 '恩施州': 'Enshi Prefecture',
 '惠州': 'Huizhou',
 '惠州市': 'Huizhou',
 '成都': 'Chengdu',
 '成都市': 'Chengdu',
 '扬州': 'Yangzhou',
 '扬州市': 'Yangzhou',
 '承德': 'Chengde',
 '承德市': 'Chengde',
 '抚州': 'Fuzhou (Jiangxi)',
 '抚州市': 'Fuzhou (Jiangxi)',
 '抚顺': 'Fushun',
 '抚顺市': 'Fushun',
 '揭阳': 'Jieyang',
 '揭阳市': 'Jieyang',
 '攀枝花': 'Panzhihua',
 '攀枝花市': 'Panzhihua',
 '文山': 'Wenshan',
 '文山壮族苗族自治州': 'Wenshan Zhuang and Miao Autonomous Prefecture',
 '文山州': 'Wenshan Prefecture',
 '文昌': 'Wenchang',
 '新乡': 'Xinxiang',
 '新乡市': 'Xinxiang',
 '新余': 'Xinyu',
 '新余市': 'Xinyu',
 '新疆': 'Xinjiang',
 '新疆兵团': 'Xinjiang Production and Construction Corps',
 '无锡': 'Wuxi',
 '无锡市': 'Wuxi',
 '日照': 'Rizhao',
 '日照市': 'Rizhao',
 '昆明': 'Kunming',
 '昆明市': 'Kunming',
 '昌吉': 'Changji',
 '昌吉回族自治州': 'Changji Hui Autonomous Prefecture',
 '昌江': 'Changjiang',
 '昌江黎族自治县': 'Changjiang Li Autonomous County',
 '昭通': 'Zhaotong',
 '昭通市': 'Zhaotong',
 '晋中': 'Jinzhong',
 '晋中市': 'Jinzhong',
 '晋城': 'Jincheng',
 '晋城市': 'Jincheng',
 '普洱': "Pu'er",
 '普洱市': "Pu'er",
 '景德镇': 'Jingdezhen',
 '景德镇市': 'Jingdezhen',
 '曲靖': 'Qujing',
 '曲靖市': 'Qujing',
 '朔州': 'Shuozhou',
 '朔州市': 'Shuozhou',
 '朝阳': 'Chaoyang',
 '朝阳市': 'Chaoyang',
 '本溪': 'Benxi',
 '本溪市': 'Benxi',
 '来宾': 'Laibin',
 '来宾市': 'Laibin',
 '杭州': 'Hangzhou',
 '杭州市': 'Hangzhou',
 '松原': 'Songyuan',
 '松原市': 'Songyuan',
 '枣庄': 'Zaozhuang',
 '枣庄市': 'Zaozhuang',
 '柳州': 'Liuzhou',
 '柳州市': 'Liuzhou',
 '株洲': 'Zhuzhou',
 '株洲市': 'Zhuzhou',
 '桂林': 'Guilin',
 '桂林市': 'Guilin',
 '梅州': 'Meizhou',
 '梅州市': 'Meizhou',
 '梧州': 'Wuzhou',
 '楚雄': 'Chuxiong',
 '楚雄州': 'Chuxiong Prefecture',
 '楚雄彝族自治州': 'Chuxiong Yi Autonomous Prefecture',
 '榆林': 'Yulin (Shaanxi)',
 '榆林市': 'Yulin (Shaanxi)',
 '武威': 'Wuwei',
 '武威市': 'Wuwei',
 '武汉': 'Wuhan',
 '武汉市': 'Wuhan',
 '毕节': 'Bijie',
 '毕节市': 'Bijie',
 '永州': 'Yongzhou',
 '永州市': 'Yongzhou',
 '汉中': 'Hanzhong',
 '汉中市': 'Hanzhong',
 '汕头': 'Shantou',
 '汕头市': 'Shantou',
 '汕尾': 'Shanwei',
 '汕尾市': 'Shanwei',
 '江苏': 'Jiangsu',
 '江西': 'Jiangxi',
 '江门': 'Jiangmen',
 '江门市': 'Jiangmen',
 '池州': 'Chizhou',
 '池州市': 'Chizhou',
 '沈阳': 'Shenyang',
 '沈阳市': 'Shenyang',
 '沧州': 'Cangzhou',
 '沧州市': 'Cangzhou',
 '河北': 'Hebei',
 '河北南网': 'South Hebei grid area',
 '河南': 'Henan',
 '河池': 'Hechi',
 '河池市': 'Hechi',
 '河源': 'Heyuan',
 '河源市': 'Heyuan',
 '泉州': 'Quanzhou',
 '泉州市': 'Quanzhou',
 '泰安': "Tai'an",
 '泰安市': "Tai'an",
 '泰州': 'Taizhou (Jiangsu)',
 '泰州市': 'Taizhou (Jiangsu)',
 '泸州': 'Luzhou',
 '泸州市': 'Luzhou',
 '洛阳': 'Luoyang',
 '洛阳市': 'Luoyang',
 '济南': 'Jinan',
 '济南市': 'Jinan',
 '济宁': 'Jining',
 '济宁市': 'Jining',
 '济源': 'Jiyuan',
 '济源市': 'Jiyuan',
 '浙江': 'Zhejiang',
 '海北藏族自治州': 'Haibei Tibetan Autonomous Prefecture',
 '海南': 'Hainan',
 '海口': 'Haikou',
 '海西蒙古族藏族自治州': 'Haixi Mongol and Tibetan Autonomous Prefecture',
 '淄博': 'Zibo',
 '淄博市': 'Zibo',
 '淮北': 'Huaibei',
 '淮北市': 'Huaibei',
 '淮南': 'Huainan',
 '淮南市': 'Huainan',
 '淮安': "Huai'an",
 '淮安市': "Huai'an",
 '深圳': 'Shenzhen',
 '深圳市': 'Shenzhen',
 '清远': 'Qingyuan',
 '温州': 'Wenzhou',
 '温州市': 'Wenzhou',
 '渭南': 'Weinan',
 '渭南市': 'Weinan',
 '湖北': 'Hubei',
 '湖南': 'Hunan',
 '湖州': 'Huzhou',
 '湖州市': 'Huzhou',
 '湘潭': 'Xiangtan',
 '湘潭市': 'Xiangtan',
 '湘西': 'Xiangxi',
 '湛江': 'Zhanjiang',
 '湛江市': 'Zhanjiang',
 '滁州': 'Chuzhou',
 '滁州市': 'Chuzhou',
 '滨州': 'Binzhou',
 '滨州市': 'Binzhou',
 '漯河': 'Luohe',
 '漯河市': 'Luohe',
 '漳州': 'Zhangzhou',
 '漳州市': 'Zhangzhou',
 '潍坊': 'Weifang',
 '潍坊市': 'Weifang',
 '潜江': 'Qianjiang',
 '潜江市': 'Qianjiang',
 '潮州': 'Chaozhou',
 '潮州市': 'Chaozhou',
 '澄迈': 'Chengmai',
 '澄迈县': 'Chengmai County',
 '澳门': 'Macao',
 '濮阳': 'Puyang',
 '濮阳市': 'Puyang',
 '烟台': 'Yantai',
 '烟台市': 'Yantai',
 '焦作': 'Jiaozuo',
 '焦作市': 'Jiaozuo',
 '牡丹江': 'Mudanjiang',
 '牡丹江市': 'Mudanjiang',
 '玉林': 'Yulin (Guangxi)',
 '玉林市': 'Yulin (Guangxi)',
 '玉溪': 'Yuxi',
 '玉溪市': 'Yuxi',
 '珠海': 'Zhuhai',
 '珠海市': 'Zhuhai',
 '琼中': 'Qiongzhong',
 '琼中黎族苗族自治县': 'Qiongzhong Li and Miao Autonomous County',
 '琼海': 'Qionghai',
 '甘南': 'Gannan',
 '甘孜': 'Garze',
 '甘肃': 'Gansu',
 '白城': 'Baicheng',
 '白城市': 'Baicheng',
 '白山': 'Baishan',
 '白山市': 'Baishan',
 '白杨': 'Baiyang',
 '白沙': 'Baisha',
 '白沙黎族自治县': 'Baisha Li Autonomous County',
 '白银': 'Baiyin',
 '白银市': 'Baiyin',
 '百色': 'Baise',
 '百色市': 'Baise',
 '益阳': 'Yiyang',
 '益阳市': 'Yiyang',
 '盐城': 'Yancheng',
 '盐城市': 'Yancheng',
 '盘锦': 'Panjin',
 '盘锦市': 'Panjin',
 '眉山': 'Meishan',
 '眉山市': 'Meishan',
 '石嘴山': 'Shizuishan',
 '石嘴山市': 'Shizuishan',
 '石家庄': 'Shijiazhuang',
 '石家庄市': 'Shijiazhuang',
 '石河子': 'Shihezi',
 '石河子市': 'Shihezi',
 '神农架地区': 'Shennongjia Forestry District',
 '福州': 'Fuzhou (Fujian)',
 '福州市': 'Fuzhou (Fujian)',
 '福建': 'Fujian',
 '福建其它': 'Fujian (other)',
 '福建近海': 'Fujian (offshore)',
 '秦皇岛': 'Qinhuangdao',
 '秦皇岛市': 'Qinhuangdao',
 '红河': 'Honghe',
 '红河哈尼族彝族自治州': 'Honghe Hani and Yi Autonomous Prefecture',
 '红河州': 'Honghe Prefecture',
 '绍兴': 'Shaoxing',
 '绍兴市': 'Shaoxing',
 '绥化': 'Suihua',
 '绥化市': 'Suihua',
 '绵阳': 'Mianyang',
 '绵阳市': 'Mianyang',
 '聊城': 'Liaocheng',
 '聊城市': 'Liaocheng',
 '肇庆': 'Zhaoqing',
 '肇庆市': 'Zhaoqing',
 '胡杨河市': 'Huyanghe',
 '自贡': 'Zigong',
 '自贡市': 'Zigong',
 '舟山': 'Zhoushan',
 '舟山市': 'Zhoushan',
 '芜湖': 'Wuhu',
 '芜湖市': 'Wuhu',
 '苏州': 'Suzhou (Jiangsu)',
 '苏州市': 'Suzhou (Jiangsu)',
 '茂名': 'Maoming',
 '茂名市': 'Maoming',
 '荆州': 'Jingzhou',
 '荆州市': 'Jingzhou',
 '荆门': 'Jingmen',
 '荆门市': 'Jingmen',
 '莆田': 'Putian',
 '莆田市': 'Putian',
 '莱芜': 'Laiwu',
 '菏泽': 'Heze',
 '菏泽市': 'Heze',
 '萍乡': 'Pingxiang',
 '萍乡市': 'Pingxiang',
 '营口': 'Yingkou',
 '营口市': 'Yingkou',
 '葫芦岛': 'Huludao',
 '葫芦岛市': 'Huludao',
 '蚌埠': 'Bengbu',
 '蚌埠市': 'Bengbu',
 '衡水': 'Hengshui',
 '衡水市': 'Hengshui',
 '衡阳': 'Hengyang',
 '衡阳市': 'Hengyang',
 '衢州': 'Quzhou',
 '衢州市': 'Quzhou',
 '襄阳': 'Xiangyang',
 '襄阳市': 'Xiangyang',
 '西北': 'Northwest China',
 '西双版纳': 'Xishuangbanna',
 '西双版纳傣族自治州': 'Xishuangbanna Dai Autonomous Prefecture',
 '西双版纳州': 'Xishuangbanna Prefecture',
 '西宁': 'Xining',
 '西宁市': 'Xining',
 '西安': "Xi'an",
 '西安市': "Xi'an",
 '西藏': 'Tibet',
 '许昌': 'Xuchang',
 '许昌市': 'Xuchang',
 '贵州': 'Guizhou',
 '贵港': 'Guigang',
 '贵港市': 'Guigang',
 '贵阳': 'Guiyang',
 '贵阳市': 'Guiyang',
 '贺州': 'Hezhou',
 '贺州市': 'Hezhou',
 '资阳': 'Ziyang',
 '赣州': 'Ganzhou',
 '赣州市': 'Ganzhou',
 '赤峰': 'Chifeng',
 '赤峰市': 'Chifeng',
 '辽宁': 'Liaoning',
 '辽源': 'Liaoyuan',
 '辽源市': 'Liaoyuan',
 '辽阳': 'Liaoyang',
 '辽阳市': 'Liaoyang',
 '达州': 'Dazhou',
 '达州市': 'Dazhou',
 '运城': 'Yuncheng',
 '运城市': 'Yuncheng',
 '连云港': 'Lianyungang',
 '连云港市': 'Lianyungang',
 '迪庆': 'Diqing',
 '迪庆州': 'Diqing Prefecture',
 '迪庆藏族自治州': 'Diqing Tibetan Autonomous Prefecture',
 '通化': 'Tonghua',
 '通化市': 'Tonghua',
 '通辽': 'Tongliao',
 '通辽市': 'Tongliao',
 '遂宁': 'Suining',
 '遂宁市': 'Suining',
 '遵义': 'Zunyi',
 '遵义市': 'Zunyi',
 '邢台': 'Xingtai',
 '邢台市': 'Xingtai',
 '邯郸': 'Handan',
 '邯郸市': 'Handan',
 '邵阳': 'Shaoyang',
 '邵阳市': 'Shaoyang',
 '郑州': 'Zhengzhou',
 '郑州市': 'Zhengzhou',
 '郴州': 'Chenzhou',
 '郴州市': 'Chenzhou',
 '鄂尔多斯': 'Ordos',
 '鄂尔多斯市': 'Ordos',
 '鄂州': 'Ezhou',
 '鄂州市': 'Ezhou',
 '酒泉': 'Jiuquan',
 '酒泉市': 'Jiuquan',
 '重庆': 'Chongqing',
 '重庆市': 'Chongqing',
 '金华': 'Jinhua',
 '金华市': 'Jinhua',
 '金昌': 'Jinchang',
 '金昌市': 'Jinchang',
 '钦州': 'Qinzhou',
 '钦州市': 'Qinzhou',
 '铁岭': 'Tieling',
 '铁岭市': 'Tieling',
 '铁门关': 'Tiemenguan',
 '铜仁': 'Tongren',
 '铜仁市': 'Tongren',
 '铜川': 'Tongchuan',
 '铜川市': 'Tongchuan',
 '铜陵': 'Tongling',
 '铜陵市': 'Tongling',
 '银川': 'Yinchuan',
 '银川市': 'Yinchuan',
 '锡林郭勒': 'Xilingol',
 '锡林郭勒盟': 'Xilingol League',
 '锦州': 'Jinzhou',
 '锦州市': 'Jinzhou',
 '镇江': 'Zhenjiang',
 '镇江市': 'Zhenjiang',
 '长春': 'Changchun',
 '长春市': 'Changchun',
 '长沙': 'Changsha',
 '长沙市': 'Changsha',
 '长治': 'Changzhi',
 '长治市': 'Changzhi',
 '阜新': 'Fuxin',
 '阜新市': 'Fuxin',
 '阜阳': 'Fuyang',
 '阜阳市': 'Fuyang',
 '防城港': 'Fangchenggang',
 '防城港市': 'Fangchenggang',
 '阳江': 'Yangjiang',
 '阳江市': 'Yangjiang',
 '阳泉': 'Yangquan',
 '阳泉市': 'Yangquan',
 '阿克苏': 'Aksu',
 '阿克苏地区': 'Aksu Prefecture',
 '阿勒泰': 'Altay',
 '阿坝': 'Ngawa',
 '阿拉善盟': 'Alxa League',
 '阿拉尔': 'Aral',
 '阿拉尔市': 'Aral',
 '陇南': 'Longnan',
 '陕西': 'Shaanxi',
 '陵水': 'Lingshui',
 '陵水黎族自治县': 'Lingshui Li Autonomous County',
 '随州': 'Suizhou',
 '雅安': "Ya'an",
 '青岛': 'Qingdao',
 '青岛市': 'Qingdao',
 '青海': 'Qinghai',
 '鞍山': 'Anshan',
 '鞍山市': 'Anshan',
 '韶关': 'Shaoguan',
 '韶关市': 'Shaoguan',
 '香港': 'Hong Kong',
 '马鞍山': "Ma'anshan",
 '马鞍山市': "Ma'anshan",
 '驻马店': 'Zhumadian',
 '驻马店市': 'Zhumadian',
 '鸡西': 'Jixi',
 '鸡西市': 'Jixi',
 '鹤壁': 'Hebi',
 '鹤壁市': 'Hebi',
 '鹤岗': 'Hegang',
 '鹤岗市': 'Hegang',
 '鹰潭': 'Yingtan',
 '鹰潭市': 'Yingtan',
 '黄冈': 'Huanggang',
 '黄冈市': 'Huanggang',
 '黄山': 'Huangshan',
 '黄石': 'Huangshi',
 '黄石市': 'Huangshi',
 '黑河': 'Heihe',
 '黑河市': 'Heihe',
 '黑龙江': 'Heilongjiang',
 '黔东南': 'Qiandongnan',
 '黔东南苗族侗族自治州': 'Qiandongnan Miao and Dong Autonomous Prefecture',
 '黔南': 'Qiannan',
 '黔南布依族苗族自治州': 'Qiannan Bouyei and Miao Autonomous Prefecture',
 '黔西南': 'Qianxinan',
 '黔西南布依族苗族自治州': 'Qianxinan Bouyei and Miao Autonomous Prefecture',
 '齐齐哈尔': 'Qiqihar',
 '齐齐哈尔市': 'Qiqihar',
 '龙岩': 'Longyan',
 '龙岩市': 'Longyan'}

TERMS = {'超高压': 'ultra-high pressure',
 '高压': 'high pressure',
 '次高压': 'sub-high pressure',
 '中压': 'medium pressure',
 '余热蒸汽': 'waste-heat steam',
 '海南.pdf 表6': 'Hainan Water Resources Bulletin 2021, Table 6',
 '青海.pdf 表11（行政分区供用水量）': 'Qinghai Water Resources Bulletin 2021, Table 11 (water supply and use by '
                         'administrative division)',
 '分区用水量数据汇总.docx（云南表）': 'Compilation of water use by division (Yunnan table)',
 '无': 'none',
 '儋州含洋浦经济开发区': 'Danzhou includes the Yangpu Economic Development Zone',
 '农业 = 农田灌溉 + 林牧渔畜；生活 = 城镇公共 + 居民生活': 'Agriculture = farmland irrigation + forestry, livestock and '
                                      'fisheries; domestic = urban public + residential use',
 '新疆公报按地州统计，兵团城市含在所在地州内、不单列；需另找《新疆生产建设兵团水资源公报》（按师统计，第一师）': 'The Xinjiang bulletin reports by prefecture; '
                                                           'XPCC cities are included in their host '
                                                           'prefecture and not listed separately; the XPCC '
                                                           'Water Resources Bulletin (reported by division, '
                                                           '1st Division) is needed',
 '新疆公报按地州统计，兵团城市含在所在地州内、不单列；需另找《新疆生产建设兵团水资源公报》（按师统计，第三师）': 'The Xinjiang bulletin reports by prefecture; '
                                                           'XPCC cities are included in their host '
                                                           'prefecture and not listed separately; the XPCC '
                                                           'Water Resources Bulletin (reported by division, '
                                                           '3rd Division) is needed',
 '新疆公报按地州统计，兵团城市含在所在地州内、不单列；需另找《新疆生产建设兵团水资源公报》（按师统计，第六师）': 'The Xinjiang bulletin reports by prefecture; '
                                                           'XPCC cities are included in their host '
                                                           'prefecture and not listed separately; the XPCC '
                                                           'Water Resources Bulletin (reported by division, '
                                                           '6th Division) is needed',
 '新疆公报按地州统计，兵团城市含在所在地州内、不单列；需另找《新疆生产建设兵团水资源公报》（按师统计，第十师）': 'The Xinjiang bulletin reports by prefecture; '
                                                           'XPCC cities are included in their host '
                                                           'prefecture and not listed separately; the XPCC '
                                                           'Water Resources Bulletin (reported by division, '
                                                           '10th Division) is needed',
 '第八师石河子市（师市合一）用水总量控制指标；2030年为11.15亿m³。口径为第八师全域，可能大于水资源公报“石河子”统计范围': 'Total water-use control target of the '
                                                                     '8th Division and Shihezi City '
                                                                     '(division and city share one '
                                                                     'administration); 11.15 × 10^8 m3 in '
                                                                     '2030. Covers the whole 8th Division '
                                                                     'and may exceed the "Shihezi" area of '
                                                                     'the Water Resources Bulletin',
 '甘肃省下达“十四五”用水总量控制指标；国土空间总体规划批复：2025年≤2.06亿m³': 'Total water-use control target for the 14th Five-Year Plan '
                                                'issued by Gansu Province; approved territorial spatial '
                                                'master plan: ≤ 2.06 × 10^8 m3 in 2025',
 '市级资源利用管控要求分区合计：克拉玛依区+白碱滩区4.3708、乌尔禾区0.0732、独山子区2.77亿m³': 'Sum of the municipal resource-use limits by '
                                                           'district: Karamay and Baijiantan districts '
                                                           '4.3708, Urho District 0.0732, Dushanzi District '
                                                           '2.77 × 10^8 m3',
 '国土空间总体规划批复明确的2025年用水总量控制值': '2025 total water-use control value stated in the approval of the territorial '
                              'spatial master plan',
 '市级生态环境分区/资源利用管控要求“不得超过34.38亿立方米”；2030年旧控制目标约35.03亿m³。注意：本研究汇编的十年平均总用水量为62.77亿m³，远高于该指标，需核对': 'Municipal '
                                                                                               'environmental '
                                                                                               'zoning / '
                                                                                               'resource-use '
                                                                                               'limit: '
                                                                                               '"shall not '
                                                                                               'exceed 34.38 '
                                                                                               '× 10^8 m3"; '
                                                                                               'earlier 2030 '
                                                                                               'target about '
                                                                                               '35.03 × 10^8 '
                                                                                               'm3. Note: '
                                                                                               'the ten-year '
                                                                                               'mean total '
                                                                                               'water use '
                                                                                               'compiled for '
                                                                                               'this study '
                                                                                               'is 62.77 × '
                                                                                               '10^8 m3, far '
                                                                                               'above this '
                                                                                               'limit; see '
                                                                                               'sheet '
                                                                                               'city_water_correction',
 '国土空间总体规划批复': 'Approval of the territorial spatial master plan',
 '《盐城市现代水网建设规划》2025年用水总量控制目标；2035年为58.04亿m³': '2025 total water-use control target of the Yancheng Modern '
                                              'Water Network Construction Plan; 58.04 × 10^8 m3 in 2035',
 '徐州“十四五”水务发展规划；2030年省级旧控制要求44.3亿m³': 'Xuzhou 14th Five-Year Water Development Plan; earlier provincial '
                                      'requirement for 2030: 44.3 × 10^8 m3',
 '国土空间总体规划批复明确值': 'Value stated in the approval of the territorial spatial master plan',
 '阿克苏地区2025年经济社会“计划内指标用水总量”，为年度计划配置量而非长期红线': 'Aksu Prefecture 2025 "total planned water use" of the economy '
                                             'and society; an annual planned allocation, not a long-term red '
                                             'line',
 '《衡水市“十四五”节水型社会建设规划》用水总量控制在15.32亿m³以内；衡水为地下水超采区，指标含超采压减过渡': 'Hengshui 14th Five-Year Plan for a '
                                                             'Water-Saving Society: total water use within '
                                                             '15.32 × 10^8 m3; Hengshui is a '
                                                             'groundwater-overdraft area and the target '
                                                             'includes a transition while overdraft is '
                                                             'reduced',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；安徽省对马鞍山市国土空间总体规划批复口径': 'On the lower Yangtze mainstem, draws on Yangtze '
                                                 'through-flow (not attributed in the bulletin); value of '
                                                 "the Anhui provincial approval of the Ma'anshan territorial "
                                                 'spatial master plan',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；约束性指标；2025年实际用水总量57.95亿m³': 'On the lower Yangtze mainstem, draws on Yangtze '
                                                      'through-flow (not attributed in the bulletin); '
                                                      'binding target; actual total water use in 2025: 57.95 '
                                                      '× 10^8 m3',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；2025年全市年度用水总量控制值': 'On the lower Yangtze mainstem, draws on Yangtze through-flow '
                                             '(not attributed in the bulletin); 2025 annual total water-use '
                                             'control value of the city',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；市级用水总量控制红线': 'On the lower Yangtze mainstem, draws on Yangtze through-flow (not '
                                       'attributed in the bulletin); municipal red line for total water use',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；江苏省“十四五”用水总量和强度控制目标口径': 'On the lower Yangtze mainstem, draws on Yangtze '
                                                  'through-flow (not attributed in the bulletin); Jiangsu '
                                                  '14th Five-Year targets for total water use and water-use '
                                                  'intensity',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；《无锡市“十四五”节约用水规划》目标': 'On the lower Yangtze mainstem, draws on Yangtze through-flow '
                                               '(not attributed in the bulletin); target of the Wuxi 14th '
                                               'Five-Year Water Conservation Plan',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；其中常规水99.24、非常规水3.76亿m³': 'On the lower Yangtze mainstem, draws on Yangtze '
                                                   'through-flow (not attributed in the bulletin); of which '
                                                   'conventional water 99.24 and non-conventional water 3.76 '
                                                   '× 10^8 m3',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；“十四五”规划目标': 'On the lower Yangtze mainstem, draws on Yangtze through-flow (not '
                                      'attributed in the bulletin); 14th Five-Year Plan target',
 '长江下游干流沿岸，取用长江过境水（公报未归属）；水利部下达的2025年用水总量控制指标': 'On the lower Yangtze mainstem, draws on Yangtze '
                                                'through-flow (not attributed in the bulletin); 2025 total '
                                                'water-use control target issued by the Ministry of Water '
                                                'Resources',
 '王淑虹《浅谈第八师石河子市“十四五”水资源利用思路》引《第八师石河子市用水总量控制实施方案》': 'Wang Shuhong, "On water resources use in the 8th '
                                                   'Division and Shihezi City during the 14th Five-Year '
                                                   'Plan", citing the Implementation Plan for Total '
                                                   'Water-Use Control of the 8th Division and Shihezi City '
                                                   '(in Chinese)',
 '甘肃省人民政府批复嘉峪关市等18个国土空间总体规划（2021–2035年）': 'Gansu Provincial Government approval of 18 territorial spatial '
                                          'master plans including Jiayuguan (2021–2035) (in Chinese)',
 '《风城油田重13井区超稠油热采与新能源融合先导试验工程环境影响报告书》（公示稿，2024-12-26）所引克拉玛依市资源利用上线': 'Karamay resource-use ceiling as cited '
                                                                     'in the environmental impact report of '
                                                                     'the Fengcheng oilfield Zhong-13 block '
                                                                     'super-heavy-oil thermal recovery and '
                                                                     'new-energy pilot project (public '
                                                                     'draft, 2024-12-26) (in Chinese)',
 '甘肃省人民政府关于金昌市国土空间总体规划的批复（甘肃一带一路网转载）': 'Gansu Provincial Government approval of the Jinchang territorial '
                                       'spatial master plan (as reposted by Gansu Belt and Road Network) (in '
                                       'Chinese)',
 '大庆市生态环境分区管控文件': 'Daqing environmental zoning control document (in Chinese)',
 '辽宁省人民政府关于《盘锦市国土空间总体规划（2021—2035年）》的批复': 'Liaoning Provincial Government approval of the Panjin Territorial '
                                          'Spatial Master Plan (2021–2035) (in Chinese)',
 '盐城市现代水网建设规划': 'Yancheng Modern Water Network Construction Plan (in Chinese)',
 '徐州“十四五”水务发展规划（人民网江苏频道报道）': "Xuzhou 14th Five-Year Water Development Plan (as reported by People's Daily "
                             'Online, Jiangsu channel) (in Chinese)',
 '陕西省人民政府公报（咸阳市国土空间总体规划批复）': 'Shaanxi Provincial Government Gazette (approval of the Xianyang territorial '
                             'spatial master plan) (in Chinese)',
 '阿克苏地区2025年国民经济和社会发展统计公报（Maptable转载）': 'Aksu Prefecture Statistical Communiqué on National Economic and '
                                        'Social Development 2025 (as reposted by Maptable) (in Chinese)',
 '衡水市“十四五”节水型社会建设规划（河北省水利系统发布）': 'Hengshui 14th Five-Year Plan for a Water-Saving Society (published by the '
                                 'Hebei water resources authorities) (in Chinese)',
 '安徽省人民政府关于马鞍山市国土空间总体规划的批复': "Anhui Provincial Government approval of the Ma'anshan territorial spatial "
                             'master plan (in Chinese)',
 '南京市用水总量约束性指标': 'Nanjing binding target for total water use (in Chinese)',
 '镇江市年度用水总量控制值': 'Zhenjiang annual total water-use control value (in Chinese)',
 '扬州市用水总量控制红线': 'Yangzhou red line for total water use (in Chinese)',
 '江苏省“十四五”用水总量和强度控制目标': 'Jiangsu 14th Five-Year targets for total water use and water-use intensity (in '
                        'Chinese)',
 '《无锡市“十四五”节约用水规划》': 'Wuxi 14th Five-Year Water Conservation Plan (in Chinese)',
 '苏州市2025年用水总量控制指标': 'Suzhou 2025 total water-use control target (in Chinese)',
 '南通市“十四五”水资源规划目标': 'Nantong 14th Five-Year water resources plan target (in Chinese)',
 '水利部下达上海市2025年用水总量控制指标': 'Ministry of Water Resources 2025 total water-use control target for Shanghai (in '
                          'Chinese)',
 '用户提供数值与来源；未逐项打开原文核对': 'Value and source supplied by the authors; originals not opened item by item',
 '用户提供数值与来源；未逐项打开原文核对；二手转载': 'Value and source supplied by the authors; originals not opened item by item; '
                             'secondary repost',
 '用户提供数值与来源说明（2026-12-21）；未附原文网址，未核对原文': 'Value and source description supplied by the authors (2026-12-21); '
                                         'no URL of the original, original not checked',
 '用户提供原文出处网站（2026-12-21）：2025 年约束性目标 ≤59.1 亿 m³；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source website supplied by the '
                                                                          'authors (2026-12-21): binding '
                                                                          '2025 target ≤ 59.1 × 10^8 m3; '
                                                                          'value matches the source; website '
                                                                          'domain only, no page URL',
 '用户提供原文出处网站（2026-12-21）：2025 年年度用水总量控制在 42.4 亿 m³（出处为江苏水利网报道）；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source website '
                                                                                         'supplied by the '
                                                                                         'authors '
                                                                                         '(2026-12-21): '
                                                                                         'annual total water '
                                                                                         'use in 2025 held '
                                                                                         'at 42.4 × 10^8 m3 '
                                                                                         '(report on the '
                                                                                         'Jiangsu Water '
                                                                                         'Resources '
                                                                                         'website); value '
                                                                                         'matches the '
                                                                                         'source; website '
                                                                                         'domain only, no '
                                                                                         'page URL',
 '用户提供原文出处网站（2026-12-21）：2025 年仍执行 39 亿 m³总量控制红线（出处为中国水利网报道，非政府原文）；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source website '
                                                                                             'supplied by '
                                                                                             'the authors '
                                                                                             '(2026-12-21): '
                                                                                             'the 39 × 10^8 '
                                                                                             'm3 red line '
                                                                                             'still applies '
                                                                                             'in 2025 '
                                                                                             '(report on '
                                                                                             'China Water '
                                                                                             'Resources '
                                                                                             'Network, not a '
                                                                                             'government '
                                                                                             'original); '
                                                                                             'value matches '
                                                                                             'the source; '
                                                                                             'website domain '
                                                                                             'only, no page '
                                                                                             'URL',
 '用户提供原文出处网站（2026-12-21）：省级“十四五”双控文件口径 53.5 亿 m³（出处为靖江市政府网站，靖江为泰州辖县级市）；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source '
                                                                                                 'website '
                                                                                                 'supplied '
                                                                                                 'by the '
                                                                                                 'authors '
                                                                                                 '(2026-12-21): '
                                                                                                 '53.5 × '
                                                                                                 '10^8 m3 '
                                                                                                 'under the '
                                                                                                 'provincial '
                                                                                                 '14th '
                                                                                                 'Five-Year '
                                                                                                 'dual-control '
                                                                                                 'document '
                                                                                                 '(source: '
                                                                                                 'Jingjiang '
                                                                                                 'city '
                                                                                                 'government '
                                                                                                 'website; '
                                                                                                 'Jingjiang '
                                                                                                 'is a '
                                                                                                 'county-level '
                                                                                                 'city of '
                                                                                                 'Taizhou); '
                                                                                                 'value '
                                                                                                 'matches '
                                                                                                 'the '
                                                                                                 'source; '
                                                                                                 'website '
                                                                                                 'domain '
                                                                                                 'only, no '
                                                                                                 'page URL',
 '用户提供原文出处网站（2026-12-21）：2025 年控制在 50 亿 m³以内；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source website supplied by the '
                                                                       'authors (2026-12-21): within 50 × '
                                                                       '10^8 m3 in 2025; value matches the '
                                                                       'source; website domain only, no page '
                                                                       'URL',
 '用户提供原文出处网站（2026-12-21）：2025 年总量控制指标 103 亿 m³，其中常规水 99.24、非常规水 3.76；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source '
                                                                                               'website '
                                                                                               'supplied by '
                                                                                               'the authors '
                                                                                               '(2026-12-21): '
                                                                                               '2025 total '
                                                                                               'control '
                                                                                               'target 103 × '
                                                                                               '10^8 m3, of '
                                                                                               'which '
                                                                                               'conventional '
                                                                                               'water 99.24 '
                                                                                               'and '
                                                                                               'non-conventional '
                                                                                               'water 3.76; '
                                                                                               'value '
                                                                                               'matches the '
                                                                                               'source; '
                                                                                               'website '
                                                                                               'domain only, '
                                                                                               'no page URL',
 '用户提供原文出处网站（2026-12-21）：2025 年控制在 46 亿 m³以内；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source website supplied by the '
                                                                       'authors (2026-12-21): within 46 × '
                                                                       '10^8 m3 in 2025; value matches the '
                                                                       'source; website domain only, no page '
                                                                       'URL',
 '用户提供原文出处网站（2026-12-21）：水利部下达 2025 年指标 112 亿 m³；上海市 2022 年官方分解方案直接引用该国家指标；数值与出处一致；仅有网站域名，未附具体页面网址': 'Source '
                                                                                                     'website '
                                                                                                     'supplied '
                                                                                                     'by the '
                                                                                                     'authors '
                                                                                                     '(2026-12-21): '
                                                                                                     '2025 '
                                                                                                     'target '
                                                                                                     'of 112 '
                                                                                                     '× 10^8 '
                                                                                                     'm3 '
                                                                                                     'issued '
                                                                                                     'by the '
                                                                                                     'Ministry '
                                                                                                     'of '
                                                                                                     'Water '
                                                                                                     'Resources; '
                                                                                                     'the '
                                                                                                     'official '
                                                                                                     'Shanghai '
                                                                                                     'allocation '
                                                                                                     'plan '
                                                                                                     'of '
                                                                                                     '2022 '
                                                                                                     'cites '
                                                                                                     'this '
                                                                                                     'national '
                                                                                                     'target; '
                                                                                                     'value '
                                                                                                     'matches '
                                                                                                     'the '
                                                                                                     'source; '
                                                                                                     'website '
                                                                                                     'domain '
                                                                                                     'only, '
                                                                                                     'no '
                                                                                                     'page '
                                                                                                     'URL',
 '十年平均总用水量；源表数值约为用水总量控制指标（34.38）的两倍，疑有重复计算，按用户核对值替换': 'Ten-year mean total water use; the compiled value is '
                                                      'about twice the total water-use control target '
                                                      '(34.38), probably double-counted, and is replaced by '
                                                      'the value checked by the authors',
 '耗水量（不含火电冷却）按源表大庆耗水率 37.37/62.77=0.595 与修正后总用水量同比缩放': 'Consumption (excluding thermal-power cooling) scaled '
                                                       'with the corrected total water use at the compiled '
                                                       'Daqing consumption ratio 37.37/62.77 = 0.595',
 '用户提供（2026-12-21），据黑龙江省/大庆市水资源公报核对': 'Supplied by the authors (2026-12-21), checked against the '
                                      'Heilongjiang and Daqing Water Resources Bulletins',
 '由上一行推算': 'Derived from the row above',
 '其他行业取用水（含一般工业）': 'Other sectors (including general industry)',
 '火力发电直流式冷却取用水': 'Thermal power, once-through cooling',
 '火力发电直流冷却取用水': 'Thermal power, once-through cooling (direct-flow)',
 '火力发电贯流式冷却取用水': 'Thermal power, once-through cooling (through-flow)',
 '其他行业（自建水源工程）': 'Other sectors (self-built water supply works)',
 '地表水': 'surface water',
 '地下水': 'groundwater',
 '地表水/地下水': 'surface water / groundwater',
 '一般地区': 'ordinary areas',
 '水资源严重短缺和超载地区': 'areas with severe water shortage or overuse',
 '水资源短缺/超载地区': 'areas with water shortage or overuse',
 '非超载区': 'areas without overuse',
 '超载区': 'areas with overuse',
 '按所在地其他行业税额×实际取水量': 'local rate for other sectors × actual withdrawal',
 '内蒙古自治区水资源税适用税额表（自治区人民政府2024年12月文件附件）': 'Inner Mongolia water resource tax rate table (annex to the '
                                         'December 2024 document of the regional government) (in Chinese)',
 '同上': 'as above',
 '关于明确我省水资源税改革试点有关政策的通知': 'Notice on policies for the water resource tax reform pilot in Shanxi Province (in '
                          'Chinese)',
 '陕西省水资源税适用税额表（陕西省人民政府公报2025年第9期）': 'Shaanxi water resource tax rate table (Shaanxi Provincial Government '
                                    'Gazette 2025, issue 9) (in Chinese)',
 '宁夏回族自治区人民政府办公厅关于水资源税改革试点有关事项的通知': 'Notice of the General Office of the Ningxia Government on the water '
                                    'resource tax reform pilot (in Chinese)',
 '晋财税〔2024〕9号': 'Jin Cai Shui [2024] No. 9',
 '宁政办规发〔2025〕1号': 'Ning Zheng Ban Gui Fa [2025] No. 1',
 '2024-12-01（追溯）': '2024-12-01 (retroactive)',
 '检索摘要已核实（原表类别为“其他行业取用水”）': 'Checked against search summaries (original category "other sectors")',
 '检索摘要已核实': 'Checked against search summaries',
 '用户提供；原文未能在线打开核对': 'Supplied by the authors; original could not be opened online',
 '检索摘要已核实（人民网、中国水利网报道）': "Checked against search summaries (reports by People's Daily Online and China Water "
                         'Resources Network)',
 '用户提供；报道确认该类地区单列税额，具体数值未能在线核对': 'Supplied by the authors; reports confirm a separate rate for these areas, '
                                 'the value could not be checked online',
 '用户核对原文确认（国家税务总局山西省税务局，2026-12-21）：水资源严重短缺地区其他行业地下水 8 元/m3': 'Confirmed by the authors against the original '
                                                              '(Shanxi Provincial Tax Service, State '
                                                              'Taxation Administration, 2026-12-21): '
                                                              'groundwater for other sectors in areas with '
                                                              'severe water shortage 8 CNY/m3',
 '用户提供；未能在线核对': 'Supplied by the authors; could not be checked online',
 '用户提供：现行表中未单列一般行业超载区倍数': 'Supplied by the authors: the current table gives no separate multiplier for '
                          'general sectors in overuse areas'}

ZH_EN = {**PLACES, **TERMS}
