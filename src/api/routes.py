"""
API 路由

实现场景配置、对话和评估的API端点。
"""

import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List

from flask import Blueprint, request, jsonify

from ..config.review_scenario import (
    ReviewScenario,
    ScenarioType,
    ReviewRole,
    DifficultyLevel,
)
from ..config.loaders import ConfigLoader
from ..engine.conversation_manager import ConversationManager
from ..engine.dialogue_generator import DialogueGenerator
from ..engine.followup_strategy import FollowUpStrategy
from ..engine.difficulty_adapter import DifficultyAdapter, AnswerQualityScore as AdapterQualityScore
from ..engine.question_classifier import QuestionClassifier
from ..engine.followup_depth_controller import FollowUpDepthController
from ..evaluation.answer_evaluator import AnswerEvaluator
from ..evaluation.score_report_generator import ScoreReportGenerator

from .models import (
    create_success_response,
    create_error_response,
    ScenarioConfig,
    SessionState,
)

# 性能优化器
from ..performance.performance_optimizer import PerformanceOptimizer, get_optimizer, init_optimizer
from ..performance.response_cache import CachedLLMClient

# 全局性能优化器实例
_performance_optimizer: Optional[PerformanceOptimizer] = None


def get_performance_optimizer() -> Optional[PerformanceOptimizer]:
    """获取性能优化器"""
    return _performance_optimizer


def init_performance_optimizer(llm_client: Optional[Any] = None) -> PerformanceOptimizer:
    """初始化性能优化器"""
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = init_optimizer(
            llm_client=llm_client,
            enable_cache=True,
            enable_summary=True,
            enable_preload=True,
            cache_size=100,
            cache_ttl=300.0,
        )
    return _performance_optimizer

# 创建蓝图
api_bp = Blueprint("api", __name__, url_prefix="/api")

# 会话存储（生产环境应使用Redis等持久化存储）
sessions: Dict[str, SessionState] = {}


def get_sessions() -> Dict[str, SessionState]:
    """获取会话存储"""
    return sessions


@api_bp.route("/scenarios", methods=["GET"])
def get_scenarios():
    """
    获取可用场景列表

    GET /api/scenarios

    Returns:
        - scenario_types: 评审场景类型列表
        - roles: 被评审角色列表
        - difficulties: 难度级别列表
    """
    try:
        # 获取等级评审知识库中的类别
        grading_qa_path = "data/grading_review_qa.json"
        try:
            with open(grading_qa_path, "r", encoding="utf-8") as f:
                grading_data = json.load(f)
            grading_categories = list(grading_data.keys()) if isinstance(grading_data, dict) else []
        except Exception:
            grading_categories = ["科室管理", "医疗质量", "患者安全", "护理管理", "药事管理"]

        # 获取飞检知识库中的类别
        inspection_qa_path = "data/inspection_qa.json"
        try:
            with open(inspection_qa_path, "r", encoding="utf-8") as f:
                inspection_data = json.load(f)
            inspection_categories = list(inspection_data.keys()) if isinstance(inspection_data, dict) else []
        except Exception:
            inspection_categories = ["核心制度执行", "危急值管理", "输血安全", "院感控制", "病历质量"]

        data = {
            "scenario_types": [
                {
                    "value": st.value,
                    "label": st.value,
                    "description": st.get_description(),
                }
                for st in ScenarioType
            ],
            "roles": [
                {
                    "value": rr.value,
                    "label": rr.value,
                    "description": rr.get_description(),
                }
                for rr in ReviewRole
            ],
            "difficulties": [
                {
                    "value": dl.value,
                    "label": dl.name_cn,
                    "code": dl.code,
                    "level": dl.level,
                    "description": dl.get_description(),
                }
                for dl in DifficultyLevel
            ],
            "grading_categories": grading_categories,
            "inspection_categories": inspection_categories,
        }

        return jsonify(create_success_response(data))

    except Exception as e:
        return jsonify(create_error_response(f"获取场景列表失败: {str(e)}")), 500


@api_bp.route("/sessions", methods=["POST"])
def create_session():
    """
    创建新会话

    POST /api/sessions
    Body: {
        "scenario_type": "等级评审",
        "review_role": "科主任",
        "difficulty": "应用",
        "max_rounds": 5,
        "enable_follow_up": true,
        "enable_time_pressure": false
    }

    Returns:
        - session_id: 会话ID
        - scenario: 场景配置
    """
    try:
        data = request.get_json() or {}

        # 解析场景配置
        scenario_type_str = data.get("scenario_type", "等级评审")
        review_role_str = data.get("review_role", "科主任")
        difficulty_str = data.get("difficulty", "应用")

        try:
            scenario_type = ScenarioType.from_string(scenario_type_str)
            review_role = ReviewRole.from_string(review_role_str)
            difficulty = DifficultyLevel.from_string(difficulty_str)
        except ValueError as e:
            return jsonify(create_error_response(f"配置错误: {str(e)}")), 400

        # 创建场景
        scenario = ReviewScenario(
            scenario_type=scenario_type,
            review_role=review_role,
            difficulty=difficulty,
            max_rounds=data.get("max_rounds", 5),
            enable_follow_up=data.get("enable_follow_up", True),
            enable_time_pressure=data.get("enable_time_pressure", False),
        )

        # 创建会话
        session_id = str(uuid.uuid4())[:8]
        scenario.session_id = session_id
        scenario.created_at = datetime.now().isoformat()

        # 创建对话管理器
        conversation_manager = ConversationManager(session_id=session_id)

        # 创建难度适配器、问题分类器、追问深度控制器
        from ..engine.difficulty_adapter import DifficultyAdapter, DifficultyLevel as AdapterDifficultyLevel
        from ..engine.question_classifier import QuestionClassifier
        from ..engine.followup_depth_controller import FollowUpDepthController

        # 将场景难度转换为适配器难度
        adapter_difficulty = AdapterDifficultyLevel.from_string(difficulty.name_cn)
        difficulty_adapter = DifficultyAdapter(initial_difficulty=adapter_difficulty)
        question_classifier = QuestionClassifier()
        followup_depth_controller = FollowUpDepthController()

        # 创建会话状态
        session_state = SessionState(
            session_id=session_id,
            scenario=ScenarioConfig(
                scenario_type=scenario_type.value,
                review_role=review_role.value,
                difficulty=difficulty.name_cn,
                max_rounds=scenario.max_rounds,
                enable_follow_up=scenario.enable_follow_up,
                enable_time_pressure=scenario.enable_time_pressure,
            ),
            conversation_manager=conversation_manager,
            current_round=0,
            is_completed=False,
            difficulty_adapter=difficulty_adapter,
            question_classifier=question_classifier,
            followup_depth_controller=followup_depth_controller,
            difficulty_change_log=[],
        )

        get_sessions()[session_id] = session_state

        # 初始化性能优化器并设置问题预加载器
        optimizer = init_performance_optimizer()
        optimizer.set_question_selector(
            lambda d: DialogueGenerator(scenario).select_next_question(d)
        )

        # 获取第一题
        dialogue_generator = DialogueGenerator(scenario)
        first_question = dialogue_generator.select_next_question(difficulty.name_cn)

        if first_question is None:
            return jsonify(create_error_response("知识库为空，无法生成问题")), 500

        # 添加评审专家问题到对话历史
        conversation_manager.add_reviewers_question(
            content=first_question.get("question", ""),
            question_id=first_question.get("id"),
            difficulty=first_question.get("difficulty"),
        )
        conversation_manager.increment_round()

        return jsonify(create_success_response({
            "session_id": session_id,
            "scenario": session_state.scenario.__dict__,
            "first_question": first_question.get("question", ""),
            "question_id": first_question.get("id"),
            "difficulty": first_question.get("difficulty"),
            "round_number": 1,
            "max_rounds": scenario.max_rounds,
        }, "会话创建成功"))

    except Exception as e:
        return jsonify(create_error_response(f"创建会话失败: {str(e)}")), 500


@api_bp.route("/dialogue", methods=["POST"])
def submit_dialogue():
    """
    提交回答，获取下一问题或评估结果

    POST /api/dialogue
    Body: {
        "session_id": "xxx",
        "answer": "回答内容"
    }

    Returns:
        - question: 下一问题（或结束信息）
        - round_number: 当前轮次
        - is_final: 是否为最后一轮
        - evaluation: 本轮评估结果（可选）
    """
    try:
        data = request.get_json() or {}
        session_id = data.get("session_id")
        answer = data.get("answer", "")

        if not session_id:
            return jsonify(create_error_response("缺少session_id")), 400

        # 获取会话
        sessions_store = get_sessions()
        session_state = sessions_store.get(session_id)

        if not session_state:
            return jsonify(create_error_response("会话不存在或已过期")), 404

        if session_state.is_completed:
            return jsonify(create_error_response("会话已结束")), 400

        conversation_manager = session_state.conversation_manager
        scenario = ReviewScenario(
            scenario_type=ScenarioType.from_string(session_state.scenario.scenario_type),
            review_role=ReviewRole.from_string(session_state.scenario.review_role),
            difficulty=DifficultyLevel.from_string(session_state.scenario.difficulty),
            max_rounds=session_state.scenario.max_rounds,
            enable_follow_up=session_state.scenario.enable_follow_up,
            enable_time_pressure=session_state.scenario.enable_time_pressure,
            session_id=session_id,
        )

        # 添加回答到对话历史
        conversation_manager.add_candidates_answer(content=answer)
        session_state.current_round += 1

        # 获取难度适配器、问题分类器、追问深度控制器
        difficulty_adapter = session_state.difficulty_adapter
        question_classifier = session_state.question_classifier
        followup_depth_controller = session_state.followup_depth_controller

        # 性能优化：获取优化器
        optimizer = get_performance_optimizer()

        # 评估回答
        recent_msgs = conversation_manager.get_recent_messages(2)
        last_question = ""
        last_answer = answer

        eval_dict = None
        difficulty_change = None

        if len(recent_msgs) >= 2:
            # 找到最近一条评审专家问题和候选人回答
            for msg in reversed(recent_msgs):
                if msg.role == "reviewer" and not last_question:
                    last_question = msg.content
                    break

            # 性能优化：检查是否需要摘要（减少token消耗）
            full_messages = conversation_manager.get_full_history()
            if optimizer and optimizer.should_summarize(len(full_messages)):
                optimizer.summarize_messages(full_messages)

            # 性能优化：获取带缓存的LLM客户端
            cached_client = optimizer.get_cached_client() if optimizer else None

            evaluator = AnswerEvaluator(llm_client=cached_client)
            evaluation_result = evaluator.evaluate(
                question=last_question,
                answer=last_answer,
                context={
                    "scenario_type": scenario.scenario_type.value,
                    "review_role": scenario.review_role.value,
                    "difficulty": scenario.difficulty.name_cn,
                },
            )

            eval_dict = evaluation_result.to_dict()

            # 性能优化：触发下一题预加载
            if optimizer:
                current_difficulty = difficulty_adapter.current_difficulty.name_cn if difficulty_adapter else scenario.difficulty.name_cn
                optimizer.trigger_preload(current_difficulty)

            # 使用难度适配器记录回答质量并获取难度变化
            if difficulty_adapter and eval_dict:
                overall_score = eval_dict.get("overall_score", 5)
                # 将评分转换为适配器使用的质量分数
                if overall_score >= 9:
                    quality_score = AdapterQualityScore.EXCELLENT
                elif overall_score >= 7:
                    quality_score = AdapterQualityScore.GOOD
                elif overall_score >= 5:
                    quality_score = AdapterQualityScore.ACCEPTABLE
                else:
                    quality_score = AdapterQualityScore.POOR

                # 记录质量并检查难度变化
                transition = difficulty_adapter.record_answer_quality(
                    quality_score, session_state.current_round
                )
                if transition:
                    difficulty_change = {
                        "from": transition.from_difficulty.name_cn,
                        "to": transition.to_difficulty.name_cn,
                        "reason": transition.reason,
                    }
                    session_state.difficulty_change_log.append(difficulty_change)

                    # 更新场景难度
                    scenario.difficulty = DifficultyLevel.from_string(transition.to_difficulty.name_cn)

                    # 更新会话状态中的难度
                    session_state.scenario.difficulty = transition.to_difficulty.name_cn

        # 检查是否结束
        if session_state.current_round >= session_state.scenario.max_rounds:
            session_state.is_completed = True
            return jsonify(create_success_response({
                "session_id": session_id,
                "round_number": session_state.current_round,
                "is_final": True,
                "evaluation": eval_dict,
                "difficulty_change": difficulty_change,
                "difficulty_adapter_stats": difficulty_adapter.get_statistics() if difficulty_adapter else None,
                "message": "评审结束，感谢参与",
            }, "最后一轮回答完成"))

        # 生成下一问题
        dialogue_generator = DialogueGenerator(scenario)

        # 使用问题分类器分析问题类型
        current_difficulty = difficulty_adapter.current_difficulty.name_cn if difficulty_adapter else scenario.difficulty.name_cn

        # 根据上一轮回答质量决定是否追问
        should_followup = (
            session_state.scenario.enable_follow_up and
            eval_dict and
            eval_dict.get("overall_score", 5) < 7
        )

        # 获取上一题信息用于追问
        last_question_obj = conversation_manager.current_question_id

        if should_followup and last_question and followup_depth_controller:
            # 使用追问深度控制器判断是否可以继续追问
            can_continue, reason = followup_depth_controller.can_continue_followup(
                eval_dict.get("overall_score", 5),
                current_difficulty
            )
            if can_continue:
                # 获取下一轮追问深度
                next_depth = followup_depth_controller.get_next_followup_depth(
                    eval_dict.get("overall_score", 5),
                    current_difficulty
                )
                # 生成追问
                original_question_dict = {
                    "question": last_question,
                    "difficulty": current_difficulty,
                    "keywords": [],
                }
                next_question_text = dialogue_generator.generate_followup_based_on_answer(
                    original_question_dict, last_answer
                )
                # 根据追问深度调整问题
                if next_depth.level > 1:
                    depth_prompt = followup_depth_controller.generate_followup_question(
                        next_depth,
                        {"original_question": last_question, "previous_answer": last_answer}
                    )
                    next_question_text = f"{next_question_text} {depth_prompt}"

                followup_depth_controller.record_followup(
                    session_state.current_round,
                    next_depth,
                    next_question_text,
                    answered=False,
                    quality_score=0,
                )

                next_question = {
                    "question": next_question_text,
                    "id": f"followup_{session_state.current_round}",
                    "difficulty": current_difficulty,
                }
                should_followup = True
            else:
                should_followup = False
                next_question = None

        if not should_followup or next_question is None:
            # 性能优化：尝试使用预加载的问题
            next_question = None
            if optimizer:
                next_question = optimizer.get_preloaded_question()

            # 如果没有预加载的问题，实时生成
            if next_question is None:
                next_question = dialogue_generator.select_next_question(current_difficulty)
            if next_question is None:
                session_state.is_completed = True
                return jsonify(create_success_response({
                    "session_id": session_id,
                    "round_number": session_state.current_round,
                    "is_final": True,
                    "evaluation": eval_dict,
                    "difficulty_change": difficulty_change,
                    "difficulty_adapter_stats": difficulty_adapter.get_statistics() if difficulty_adapter else None,
                    "message": "问题已问完，评审结束",
                }, "问题库已用完"))
            next_question_text = next_question.get("question", "")

            # 使用问题分类器分析问题类型并提供合适的追问
            if question_classifier:
                q_type = question_classifier.classify(next_question_text)
                next_question["question_type"] = q_type.name_cn

        # 添加问题到对话历史
        conversation_manager.add_reviewers_question(
            content=next_question.get("question", next_question_text),
            question_id=next_question.get("id"),
            difficulty=next_question.get("difficulty"),
        )
        conversation_manager.increment_round()

        return jsonify(create_success_response({
            "session_id": session_id,
            "question": next_question.get("question", next_question_text),
            "question_id": next_question.get("id"),
            "difficulty": next_question.get("difficulty"),
            "question_type": next_question.get("question_type"),
            "round_number": session_state.current_round,
            "is_final": False,
            "evaluation": eval_dict,
            "difficulty_change": difficulty_change,
            "difficulty_adapter_stats": difficulty_adapter.get_statistics() if difficulty_adapter else None,
            "followup_triggered": should_followup,
        }, "回答已记录"))

    except Exception as e:
        return jsonify(create_error_response(f"对话处理失败: {str(e)}")), 500


@api_bp.route("/evaluate", methods=["POST"])
def get_evaluation():
    """
    获取当前对话综合评估报告

    POST /api/evaluate
    Body: {
        "session_id": "xxx"
    }

    Returns:
        - report: 综合评估报告
    """
    try:
        data = request.get_json() or {}
        session_id = data.get("session_id")

        if not session_id:
            return jsonify(create_error_response("缺少session_id")), 400

        # 获取会话
        sessions_store = get_sessions()
        session_state = sessions_store.get(session_id)

        if not session_state:
            return jsonify(create_error_response("会话不存在或已过期")), 404

        conversation_manager = session_state.conversation_manager

        # 获取所有问答对并构建评估数据
        dialogue_history = conversation_manager.get_dialogue_for_evaluation()

        # 解析对话历史，构建 round_evaluations 格式
        round_evaluations: List[Dict[str, Any]] = []
        current_round_data: Dict[str, Any] = {}

        for msg in dialogue_history:
            if msg["role"] == "reviewer":
                if current_round_data:
                    # 保存上一轮
                    if "question" in current_round_data and "answer" in current_round_data:
                        round_evaluations.append(current_round_data)
                    current_round_data = {}
                current_round_data["question"] = msg["content"]
            elif msg["role"] == "candidate":
                current_round_data["answer"] = msg["content"]
                # 创建模拟的评估结果
                evaluator = AnswerEvaluator()
                eval_result = evaluator.evaluate(
                    question=current_round_data.get("question", ""),
                    answer=msg["content"],
                )
                current_round_data["evaluation"] = eval_result

        # 保存最后一轮
        if current_round_data and "question" in current_round_data and "answer" in current_round_data:
            round_evaluations.append(current_round_data)

        # 生成评估报告
        report_generator = ScoreReportGenerator()
        report = report_generator.generate_report(
            scenario_type=session_state.scenario.scenario_type,
            review_role=session_state.scenario.review_role,
            round_evaluations=round_evaluations,
        )

        return jsonify(create_success_response({
            "session_id": session_id,
            "report": report.to_dict(),
            "session_summary": conversation_manager.get_round_summary(),
        }, "评估报告生成成功"))

    except Exception as e:
        return jsonify(create_error_response(f"生成评估报告失败: {str(e)}")), 500


@api_bp.route("/sessions/<session_id>", methods=["GET"])
def get_session(session_id: str):
    """
    获取会话状态

    GET /api/sessions/<session_id>
    """
    try:
        sessions_store = get_sessions()
        session_state = sessions_store.get(session_id)

        if not session_state:
            return jsonify(create_error_response("会话不存在或已过期")), 404

        conversation_manager = session_state.conversation_manager

        return jsonify(create_success_response({
            "session_id": session_id,
            "scenario": session_state.scenario.__dict__,
            "current_round": session_state.current_round,
            "max_rounds": session_state.scenario.max_rounds,
            "is_completed": session_state.is_completed,
            "created_at": session_state.created_at,
            "last_activity": session_state.last_activity,
            "dialogue_history": conversation_manager.get_full_history(),
        }))

    except Exception as e:
        return jsonify(create_error_response(f"获取会话状态失败: {str(e)}")), 500


@api_bp.route("/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id: str):
    """
    删除会话

    DELETE /api/sessions/<session_id>
    """
    try:
        sessions_store = get_sessions()
        if session_id in sessions_store:
            del sessions_store[session_id]
            return jsonify(create_success_response({"session_id": session_id}, "会话已删除"))
        else:
            return jsonify(create_error_response("会话不存在")), 404

    except Exception as e:
        return jsonify(create_error_response(f"删除会话失败: {str(e)}")), 500


@api_bp.route("/health", methods=["GET"])
def health_check():
    """
    健康检查

    GET /api/health
    """
    return jsonify(create_success_response({
        "status": "healthy",
        "active_sessions": len(get_sessions()),
        "timestamp": datetime.now().isoformat(),
    }))


@api_bp.route("/performance/stats", methods=["GET"])
def get_performance_stats():
    """
    获取性能统计

    GET /api/performance/stats

    Returns:
        - cache_stats: 缓存命中率统计
        - summarizations: 摘要次数
        - preloads: 预加载次数
        - llm_calls_saved: 节省的LLM调用次数
    """
    try:
        optimizer = get_performance_optimizer()
        if not optimizer:
            return jsonify(create_success_response({
                "cache_stats": {"enabled": False},
                "summarizations": 0,
                "preloads": 0,
                "llm_calls_saved": 0,
                "message": "性能优化器未启用",
            }))

        stats = optimizer.get_stats()
        return jsonify(create_success_response(stats))

    except Exception as e:
        return jsonify(create_error_response(f"获取性能统计失败: {str(e)}")), 500


@api_bp.route("/performance/cache/clear", methods=["POST"])
def clear_performance_cache():
    """
    清空性能缓存

    POST /api/performance/cache/clear
    """
    try:
        optimizer = get_performance_optimizer()
        if optimizer:
            optimizer.clear_cache()
            return jsonify(create_success_response({"cleared": True}, "缓存已清空"))
        return jsonify(create_error_response("性能优化器未启用")), 500

    except Exception as e:
        return jsonify(create_error_response(f"清空缓存失败: {str(e)}")), 500
