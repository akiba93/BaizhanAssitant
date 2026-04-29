#!/usr/bin/env python3
"""
百战组队优化器 - 按BOSS技能缺口分组
目标: 2输出+1奶为一组，让全队缺失技能的BOSS冲突最少

用法: python3 team_optimizer.py
"""
import sys
import os
from collections import defaultdict
from itertools import combinations

sys.path.insert(0, os.path.dirname(__file__))
from bai_zhan_db import get_db

# 81-100号BOSS列表（本周）
BOSSES_81_100 = [
    "司徒一一", "鬼影小次郎", "秦雷", "方宇谦", "冯度",
    "源明雅", "华鹤炎", "罗翼", "程沐华·青年", "悉达罗摩",
    "阿依努尔", "方宇谦", "冯度", "上杉勇刀", "源明雅",
    "恶战日轮山城", "钱宗龙", "程沐华·青年", "韦柔丝", "谢云流·青年"
]

def get_boss_drops(boss_name):
    conn = get_db()
    cursor = conn.cursor()
    results = cursor.execute("""
        SELECT skill_name FROM boss_drops WHERE boss_name LIKE ?
    """, (f"%{boss_name}%",)).fetchall()
    conn.close()
    return [r['skill_name'] for r in results]

def get_char_missing_skills(char_id):
    """获取角色缺失的10级和9级技能"""
    conn = get_db()
    cursor = conn.cursor()
    owned = cursor.execute("""
        SELECT skill_name, skill_level FROM skills WHERE character_id = ?
    """, (char_id,)).fetchall()
    owned_dict = {r['skill_name']: r['skill_level'] for r in owned}
    conn.close()
    
    unique_bosses = list(dict.fromkeys(BOSSES_81_100))
    
    all_boss_skills = {}
    for boss in unique_bosses:
        for skill in get_boss_drops(boss):
            if skill not in all_boss_skills:
                all_boss_skills[skill] = boss
    
    miss_10 = []
    miss_9 = []
    for skill, boss in all_boss_skills.items():
        lvl = owned_dict.get(skill, 0)
        if lvl < 10:
            miss_10.append((skill, boss, lvl))
            if lvl < 9:
                miss_9.append((skill, boss, lvl))
    
    return miss_10, miss_9

def get_all_characters():
    conn = get_db()
    cursor = conn.cursor()
    chars = cursor.execute("""
        SELECT id, name, server, is_dps, is_n, owner, is_CD
        FROM characters
    """).fetchall()
    conn.close()
    return [(c['id'], c['name'], c['server'], c['is_dps'], c['is_n'], c['owner'], c['is_CD']) for c in chars]

def calculate_team_conflict(team_char_ids, miss_10_all, miss_9_all):
    """
    计算队伍在10级技能上的冲突程度
    team_char_ids: [char_id, ...]
    返回: (冲突分数, 每个BOSS被多少角色需要)
    """
    boss_need_count = defaultdict(set)  # boss -> set of char_ids
    
    for char_id in team_char_ids:
        for skill, boss, _ in miss_10_all.get(char_id, []):
            boss_need_count[boss].add(char_id)
    
    # 冲突分数 = 有多人同时需要的技能总数
    conflict = 0
    for boss, chars in boss_need_count.items():
        if len(chars) > 1:
            conflict += len(chars) - 1  # 每人贡献1，多的算冲突
    
    return conflict, boss_need_count

def optimize_teams():
    characters = get_all_characters()
    
    if len(characters) < 3:
        print("❌ 角色数量不足，需要至少3个角色（2输出+1奶）")
        return
    
    # 分离输出和奶（只选未打CD的角色，去重，同角色不会同时为两个不同位置）
    # 格式: (char_id, name, server, owner)
    dps_list = [(c[0], c[1], c[2], c[5]) for c in characters if c[3] == 1 and c[6] == 0]
    healer_list = [(c[0], c[1], c[2], c[5]) for c in characters if c[4] == 1 and c[6] == 0]
    
    # 去重（双心法角色只出现一次）
    dps_list_unique = []
    seen_dps = set()
    for d in dps_list:
        if d[0] not in seen_dps:
            dps_list_unique.append(d)
            seen_dps.add(d[0])
    
    healer_list_unique = []
    seen_healer = set()
    for h in healer_list:
        if h[0] not in seen_healer:
            healer_list_unique.append(h)
            seen_healer.add(h[0])
    
    dps_list = dps_list_unique
    healer_list = healer_list_unique
    
    # 获取所有角色的缺失技能
    miss_10_all = {}
    miss_9_all = {}
    char_names = {}
    
    for char in characters:
        char_id, name, server, _, _, _, _ = char
        miss_10, miss_9 = get_char_missing_skills(char_id)
        miss_10_all[char_id] = miss_10
        miss_9_all[char_id] = miss_9
        char_names[char_id] = f"{name}"
    
    # 收集所有BOSS掉落技能
    unique_bosses = list(dict.fromkeys(BOSSES_81_100))
    all_drops = {}
    for boss in unique_bosses:
        for skill in get_boss_drops(boss):
            if skill not in all_drops:
                all_drops[skill] = boss
    
    # 生成所有可能的队伍组合（2输出+1奶）
    teams = []
    for dps1_idx, dps1 in enumerate(dps_list):
        for dps2_idx in range(dps1_idx + 1, len(dps_list)):
            dps2 = dps_list[dps2_idx]
            for healer in healer_list:
                # 确保三人不同
                char_ids = [dps1[0], dps2[0], healer[0]]
                if len(set(char_ids)) != 3:
                    continue
                
                # 确保三人属于不同owner
                owners = [dps1[3], dps2[3], healer[3]]
                if len(set(owners)) != 3:
                    continue
                
                conflict, boss_need_count = calculate_team_conflict(char_ids, miss_10_all, miss_9_all)
                
                # 统计每个角色的需求
                char_needs = {}
                for char_id in char_ids:
                    by_boss = defaultdict(list)
                    for skill, boss, lvl in miss_10_all.get(char_id, []):
                        by_boss[boss].append((skill, lvl))
                    char_needs[char_id] = by_boss
                
                teams.append({
                    'conflict': conflict,
                    'chars': char_ids,
                    'boss_need': boss_need_count,
                    'char_needs': char_needs
                })
    
    # 按冲突分数排序（低的在前）
    teams.sort(key=lambda x: x['conflict'])
    
    if not teams:
        print("❌ 找不到符合条件的队伍（需要3个不同owner的角色）")
        print("   当前owner分布:")
        # 统计owner分布
        owner_chars = defaultdict(list)
        for c in characters:
            owner = c[5] if c[5] else '(未设置)'
            owner_chars[owner].append(c[1])
        for owner, chars in owner_chars.items():
            print(f"   {owner}: {', '.join(chars)}")
        print("\n💡 请确保至少有3个不同owner的角色，并设置好标签（输出/奶）")
        return
    
    # 使用最优方案
    best = teams[0]
    
    # 计算技能需求统计
    skill_need_count = defaultdict(int)  # skill -> 多少人需要
    for char_id in best['chars']:
        seen = set()
        for skill, boss, lvl in miss_10_all.get(char_id, []):
            if skill not in seen:
                seen.add(skill)
                skill_need_count[skill] += 1
    
    # 按需求人数分组
    by_need1 = []  # 仅1人需要
    by_need2 = []  # 2人需要
    by_need3 = []  # 3人需要
    for skill, boss in all_drops.items():
        cnt = skill_need_count.get(skill, 0)
        if cnt == 1:
            by_need1.append((skill, boss))
        elif cnt == 2:
            by_need2.append((skill, boss))
        elif cnt >= 3:
            by_need3.append((skill, boss))
    
    # 按BOSS分组
    def group_by_boss(skill_list):
        groups = defaultdict(list)
        for skill, boss in skill_list:
            groups[boss].append(skill)
        return groups
    
    # 输出结果
    print("=" * 55)
    print("📊 三人队伍技能需求分析")
    print("=" * 55)
    print(f"\n总可刷技能: {len(all_drops)} 个")
    print(f"仅1人需求: {len(by_need1)} 个 ✅")
    print(f"2人需求: {len(by_need2)} 个 ⚠️")
    print(f"3人需求: {len(by_need3)} 个")
    
    # 冲突最少的BOSS
    groups1 = group_by_boss(by_need1)
    sorted_bosses1 = sorted(groups1.keys(), key=lambda b: len(groups1[b]), reverse=True)
    
    print(f"\n{'='*55}")
    print("🎯 冲突最少的BOSS（优先刷）")
    print("=" * 55)
    for boss in sorted_bosses1[:5]:
        skills = groups1[boss]
        print(f"\n【{boss}】({len(skills)}个技能仅1人需要)")
        for s in skills[:5]:
            print(f"   · {s}")
        if len(skills) > 5:
            print(f"   ...还有{len(skills)-5}个")
    
    # 冲突最多的BOSS
    all_conflict = by_need2 + by_need3
    groups_conflict = group_by_boss(all_conflict)
    sorted_bosses_conflict = sorted(groups_conflict.keys(), key=lambda b: len(groups_conflict[b]), reverse=True)
    
    print(f"\n{'='*55}")
    print("⚠️  冲突最多的BOSS（需协调）")
    print("=" * 55)
    for boss in sorted_bosses_conflict[:5]:
        cnt = len(groups_conflict[boss])
        who = "3人" if boss in group_by_boss(by_need3) else "2人"
        skills = groups_conflict[boss]
        print(f"\n【{boss}】({cnt}个技能{who}需要)")
        for s in skills[:5]:
            print(f"   · {s}")
        if len(skills) > 5:
            print(f"   ...还有{len(skills)-5}个")
    
    print(f"\n{'='*55}")
    print("💡 刷技能建议")
    print("=" * 55)
    print("1. 优先刷三人冲突最少的BOSS（无竞争）")
    print("2. 冲突多的BOSS轮流刷，或根据等级差距分配")
    
    # 输出最优组队
    print(f"\n{'='*55}")
    print("🎯 最优组队方案（冲突最少）")
    print("=" * 55)
    
    char_display = []
    for char_id in best['chars']:
        char = next((c for c in characters if c[0] == char_id), None)
        if char:
            owner = char[5] if char[5] else '(未设置)'
            role = []
            if char[3] == 1: role.append("输出")
            if char[4] == 1: role.append("奶")
            cd = '✅' if char[6] == 0 else '❌'
            char_display.append(f"{char[1]}({char[2]}/{owner}):{'/'.join(role)} {cd}")
    
    print(f"\n队伍: {' + '.join(char_display)}")
    print(f"冲突分数: {best['conflict']}（越低越少冲突）")
    
    # 每人详细
    for char_id in best['chars']:
        char = next((c for c in characters if c[0] == char_id), None)
        if not char:
            continue
        
        miss_10 = miss_10_all.get(char_id, [])
        miss_9 = miss_9_all.get(char_id, [])
        
        by_boss = best['char_needs'].get(char_id, {})
        boss_sorted = sorted(by_boss.items(), key=lambda x: len(x[1]), reverse=True)
        
        owner = char[5] if char[5] else '(未设置)'
        print(f"\n👤 {char[1]}({char[2]}/{owner})")
        print(f"   缺10级: {len(miss_10)}个 | 缺9级: {len(miss_9)}个")
        print(f"   优先刷: ", end="")
        if boss_sorted:
            top_boss, top_skills = boss_sorted[0]
            skills_str = ','.join([s for s, _ in top_skills[:3]])
            print(f"【{top_boss}】的 {skills_str} 等{len(top_skills)}个")
        else:
            print("无缺失")

if __name__ == '__main__':
    optimize_teams()
