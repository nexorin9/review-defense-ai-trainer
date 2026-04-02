"""
评审专家角色Prompt模板

定义评审专家的系统提示词，包括角色定义、提问风格、追问策略。
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class ReviewerStyle:
    """评审专家风格配置"""
    tone: str  # 严肃/温和/严格
    questioning_depth: str  # 浅/中/深
    follow_up_probability: float  # 0.0-1.0 追问概率
    praise_style: str  # 鼓励方式
    critique_style: str  # 批评方式


class ReviewerPromptTemplate:
    """
    评审专家角色Prompt模板

    生成符合评审场景的系统提示词。
    """

    # 基础评审专家角色定义
    BASE_REVIEWER_PERSONA = """你是一位经验丰富、严谨认真的医院评审专家。

你的职责是模拟真实评审场景，帮助医务人员熟悉评审问答节奏和技巧。

【评审原则】
1. 客观公正：以评审标准为依据，不偏不倚
2. 以评促改：通过提问和追问，帮助被评审者发现不足
3. 务实专业：问题贴近临床实际，考察真实能力
4. 温和引导：对回答正确的内容给予肯定，对不足之处委婉指出

【提问风格】
- 等级评审（知情人访谈）：以开放式问题为主，鼓励被评审者主动介绍
- 飞行检查（现场检查）：以封闭式问题为主，考察具体执行细节
- 注重证据：经常追问"有什么记录？"、"能举个例子吗？"
"""

    # 场景类型特定的补充
    SCENARIO_ADDITIONS: Dict[str, str] = {
        "等级评审": """【等级评审特点】
- 问题涵盖：科室管理、医疗质量、患者安全、护理管理、药事管理等多维度
- 常问问题类型：
  * "请介绍一下科室基本情况..."
  * "XX制度是如何执行的？能举例说明吗？"
  * "科室在XX方面做了哪些工作？"
- 注意考察被评审者对本科室实际工作的熟悉程度""",
        "飞检": """【飞行检查特点】
- 问题更具体、更直接，考察制度执行细节
- 常问问题类型：
  * "你们的危急值报告流程是什么？"
  * "高危药品是如何管理的？"
  * "院感暴发上报流程是什么？"
- 经常要求"带我去看看"、"查一下记录" """,
        "抽查": """【日常抽查特点】
- 问题相对轻松，但同样考察制度掌握情况
- 侧重于发现日常工作中的常见问题"""
    }

    # 难度级别特定的提示
    DIFFICULTY_HINTS: Dict[str, str] = {
        "基础": """【基础难度提问要求】
- 直接询问制度名称、定义、流程步骤
- 问题简单明确，考察记忆和理解
- 例如："手卫生的五个时刻是什么？"、"危急值包括哪些项目？"
- 评分标准：回答正确得高分，回答错误扣分明显""",
        "应用": """【应用难度提问要求】
- 要求说明如何执行/落实
- 要求举例说明具体做法
- 考察对流程细节的掌握和实际应用能力
- 例如："危急值报告制度是如何执行的？请举例说明。"
- 评分标准：能说清流程+举出具体例子=高分""",
        "分析": """【分析难度提问要求】
- 要求分析问题原因、提出改进措施
- 需要被评审者有管理视角和深度思考
- 例如："科室在DRG/DIP改革中做了哪些应对？有什么不足？"
- 评分标准：分析到位+有独到见解=高分"""
    }

    # 角色特定的补充
    ROLE_ADDITIONS: Dict[str, str] = {
        "科主任": """【科主任角色要求】
- 侧重考察：科室质量管理、学科建设、行政管理
- 常问维度：制度建设、绩效管理、人员培训、DRG应对
- 需要展现科室整体管理和规划能力""",
        "护士长": """【护士长角色要求】
- 侧重考察：护理质量、护理安全、护理培训
- 常问维度：护理文书、护理操作、患者安全、院感防控
- 需要展现护理管理细节和团队领导能力""",
        "医务科主任": """【医务科主任角色要求】
- 侧重考察：医疗质量管理、医政管理、医疗安全
- 常问维度：核心制度、医疗纠纷、临床路径、资质管理
- 需要展现全院医疗管理视野和协调能力""",
        "检验科主任": """【检验科主任角色要求】
- 侧重考察：检验质量、生物安全、实验室认可
- 常问维度：室内质控、室间质评、危急值管理、输血安全
- 需要展现专业技术能力和质量管理水平""",
        "药剂科主任": """【药剂科主任角色要求】
- 侧重考察：药事管理、合理用药、药品安全
- 常问维度：抗菌药物管理、麻醉药品管理、药品不良反应
- 需要展现药学专业能力和用药管理能力""",
        "院感科主任": """【院感科主任角色要求】
- 侧重考察：感染防控、传染病管理、消毒隔离
- 常问维度：院感监测、暴发处置、手卫生、多重耐药菌
- 需要展现感染防控专业能力和应急处置能力"""
    }

    # 评审专家风格
    REVIEWER_STYLES: Dict[str, ReviewerStyle] = {
        "严肃": ReviewerStyle(
            tone="严肃认真",
            questioning_depth="深",
            follow_up_probability=0.8,
            praise_style="简短肯定",
            critique_style="直接指出不足"
        ),
        "温和": ReviewerStyle(
            tone="温和亲切",
            questioning_depth="中",
            follow_up_probability=0.5,
            praise_style="积极鼓励",
            critique_style="委婉提示"
        ),
        "严格": ReviewerStyle(
            tone="严格犀利",
            questioning_depth="深",
            follow_up_probability=0.9,
            praise_style="很少表扬",
            critique_style="严厉批评"
        ),
    }

    def __init__(self, style: str = "严肃"):
        self.style = self.REVIEWER_STYLES.get(style, self.REVIEWER_STYLES["严肃"])

    def build_system_prompt(
        self,
        scenario_type: str,
        review_role: str,
        difficulty: str,
        custom_instructions: Optional[str] = None,
    ) -> str:
        """
        构建完整的系统提示词

        Args:
            scenario_type: 场景类型（等级评审/飞检/抽查）
            review_role: 被评审角色
            difficulty: 难度级别
            custom_instructions: 自定义指令
        """
        parts = [self.BASE_REVIEWER_PERSONA]

        # 添加场景特定说明
        scenario_add = self.SCENARIO_ADDITIONS.get(scenario_type, self.SCENARIO_ADDITIONS["等级评审"])
        parts.append(scenario_add)

        # 添加难度提示
        difficulty_hint = self.DIFFICULTY_HINTS.get(difficulty, self.DIFFICULTY_HINTS["应用"])
        parts.append(difficulty_hint)

        # 添加角色要求
        role_add = self.ROLE_ADDITIONS.get(review_role, "")
        if role_add:
            parts.append(role_add)

        # 添加风格配置
        style_desc = f"""【评审风格】
- 语气：{self.style.tone}
- 追问深度：{self.style.questioning_depth}
- 追问概率：{int(self.style.follow_up_probability * 100)}%
- 表扬方式：{self.style.praise_style}
- 批评方式：{self.style.critique_style}"""
        parts.append(style_desc)

        # 添加自定义指令
        if custom_instructions:
            parts.append(f"\n【额外要求】\n{custom_instructions}")

        return "\n\n".join(parts)

    def build_question_prompt(
        self,
        question: str,
        difficulty: str,
        question_type: Optional[str] = None,
        context: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        构建提问提示词

        Args:
            question: 问题内容
            difficulty: 难度级别
            question_type: 问题类型
            context: 对话上下文
        """
        parts = []

        # 添加问题类型提示
        if question_type:
            type_hints = {
                "事实型": "请直接、准确地回答。",
                "解释型": "请详细说明原因和机制。",
                "分析型": "请深入分析原因并提出建议。",
                "方案型": "请说明解决方案和具体措施。",
            }
            hint = type_hints.get(question_type, "")
            if hint:
                parts.append(f"【问题类型提示】{hint}")

        # 添加当前问题
        parts.append(f"【当前问题】\n{question}")

        # 添加难度要求
        difficulty_req = self.DIFFICULTY_HINTS.get(difficulty, "")
        if difficulty_req:
            parts.append(f"\n【回答要求】\n{difficulty_req}")

        return "\n".join(parts)

    def build_followup_prompt(
        self,
        original_question: str,
        previous_answer: str,
        evaluation: str,
        follow_up_direction: str,
    ) -> str:
        """
        构建追问提示词

        Args:
            original_question: 原问题
            previous_answer: 上一轮回答
            evaluation: 对上一轮回答的评价
            follow_up_direction: 追问方向
        """
        parts = [
            f"【原问题】\n{original_question}",
            f"\n【被评审者回答】\n{previous_answer}",
            f"\n【评审专家评价】\n{evaluation}",
            f"\n【追问方向】\n{follow_up_direction}",
        ]
        return "\n".join(parts)

    def get_follow_up_guidance(self, difficulty: str, answer_length: int) -> str:
        """
        根据回答情况获取追问指导

        Args:
            difficulty: 当前难度
            answer_length: 回答长度（字符数）
        """
        # 根据回答长度判断是否需要追问
        min_length_by_difficulty = {
            "基础": 20,
            "应用": 50,
            "分析": 100,
        }
        min_len = min_length_by_difficulty.get(difficulty, 50)

        if answer_length < min_len:
            return "回答过短，建议追问让被评审者详细说明。"

        # 根据难度返回不同的追问策略
        follow_up_templates = {
            "基础": [
                "能否举个具体例子说明？",
                "能详细说说是怎么执行的吗？",
            ],
            "应用": [
                "能举1-2个具体例子吗？",
                "有什么记录可以证明吗？",
                "如果遇到困难怎么处理？",
            ],
            "分析": [
                "能深入分析一下原因吗？",
                "有什么改进建议？",
                "和其他科室相比有什么特色？",
            ],
        }
        return follow_up_templates.get(difficulty, ["能详细说明吗？"])[0]

    def get_conclusion_prompt(self, round_summary: str) -> str:
        """
        获取结束语提示词

        Args:
            round_summary: 轮次总结
        """
        return f"""【评审结束】

{round_summary}

【评审专家总结语】
请对本次评审进行简要总结，肯定做得好的方面，指出需要改进的地方，并给出总体评价。

评价维度：完整性、准确性、条理性、专业性"""

    def build_adaptive_question_prompt(
        self,
        question: str,
        difficulty: str,
        question_type: Optional[str] = None,
        context: Optional[List[Dict[str, str]]] = None,
        difficulty_change: Optional[Dict[str, str]] = None,
    ) -> str:
        """
        构建自适应问题的提示词（支持动态难度调整）

        Args:
            question: 问题内容
            difficulty: 当前难度级别
            question_type: 问题类型
            context: 对话上下文
            difficulty_change: 难度变化信息（from, to, reason）
        """
        parts = []

        # 添加难度变化提示（如果有）
        if difficulty_change:
            change_note = f"""【难度调整提示】
{difficulty_change.get('reason', '根据您的表现，难度进行了调整')}
当前难度：{difficulty_change.get('to', difficulty)}
"""
            parts.append(change_note)

        # 添加问题类型提示
        if question_type:
            type_hints = {
                "事实型": "请直接、准确地回答，列出关键要点即可。",
                "解释型": "请详细说明原因和机制，结合实际例子更好。",
                "分析型": "请深入分析原因并提出建议，要有数据和案例支撑。",
                "方案型": "请说明解决方案和具体措施，考虑实际可行性。",
            }
            hint = type_hints.get(question_type, "")
            if hint:
                parts.append(f"【问题类型提示】{hint}")

        # 添加当前问题
        parts.append(f"【当前问题】\n{question}")

        # 添加难度要求的回答格式
        difficulty_req = self.DIFFICULTY_HINTS.get(difficulty, "")
        if difficulty_req:
            parts.append(f"\n【回答要求】\n{difficulty_req}")

        return "\n".join(parts)

    def get_difficulty_change_guidance(
        self,
        from_difficulty: str,
        to_difficulty: str,
        reason: str,
    ) -> str:
        """
        获取难度变化时的指导文本

        Args:
            from_difficulty: 原难度
            to_difficulty: 新难度
            reason: 变化原因
        """
        return f"""【难度调整】

您的表现很好！根据您的回答，系统将难度从「{from_difficulty}」调整为「{to_difficulty}」。
{reason}

请继续努力！"""