import type { Detail } from "./ReviewDetail";

export interface ReplayCase {
  id: string;
  title: string;
  sourceUrl: string;
  detail: Detail;
}

const PROMOTION_RULE_EVIDENCE = {
  evidenceId: "EV-HUNK-003",
  filePath: "saleor/graphql/discount/mutations/promotion/promotion_rule_create.py",
  lineStart: 31,
  lineEnd: 72,
  source: "diff",
  excerpt: `class PromotionRuleCreateInput(PromotionRuleInput):

class PromotionRuleCreateError(Error):
    code = PromotionRuleCreateErrorCode(description="The error code.", required=True)
    rules_limit = graphene.Int(
        description="Limit of rules with orderPredicate defined."
    )

class PromotionRuleCreate(ModelMutation):
    def clean_input(self, info, instance, data, **kwargs):
        cleaned_input = super().clean_input(info, instance, data, **kwargs)
        errors: defaultdict[str, list[ValidationError]] = defaultdict(list)
        promotion = cleaned_input["promotion"]
        promotion_type = promotion.type
        clean_promotion_rule(
            cleaned_input,
            promotion_type,
            errors,
            PromotionRuleCreateErrorCode,
        )`,
};

const VALIDATION_EVIDENCE = {
  evidenceId: "EV-HUNK-005",
  filePath: "saleor/graphql/discount/tests/test_validators.py",
  lineStart: 63,
  lineEnd: 588,
  source: "diff",
  excerpt: `def test_promotion_rule_validation_rejects_mixed_predicates(...):
    # A catalogue predicate cannot be combined with checkout/order predicates.
    errors = validate_promotion_rule(...)
    assert errors["cataloguePredicate"]

def test_order_predicate_rule_limit(...):
    # The configured order-predicate rule limit is enforced.
    errors = validate_promotion_rule(...)
    assert errors["orderPredicate"]`,
};

const CALCULATION_EVIDENCE = {
  evidenceId: "EV-HUNK-002",
  filePath: "saleor/checkout/base_calculations.py",
  lineStart: 28,
  lineEnd: 64,
  source: "diff",
  excerpt: `def calculate_base_line_unit_price(...):
    """Calculate line unit price including discounts and vouchers.

    The price includes catalogue promotions, specific product and applied once per order
    voucher discounts.
    The price does not include the entire order discount.
    """

def calculate_base_line_total_price(
    line_info: "CheckoutLineInfo",
    channel: "Channel",
    include_voucher: bool = True,
) -> Money:`,
};

export const REPLAY_CASES: ReplayCase[] = [{
  id: "case-003",
  title: "订单促销规则与折扣计算",
  sourceUrl: "https://github.com/saleor/saleor/pull/14696",
  detail: {
    reviewId: "replay-business-case-003",
    status: "complete",
    inputLevel: "L1",
    limitations: ["这是预先生成的公开示例；不会调用模型，也不会读取你的本地仓库。"],
    briefAvailable: false,
    events: [
      { sequence: 1, status: "complete", phase: "requirement_interpretation", message: "已整理促销适用范围、规则互斥和折扣计算语义。" },
      { sequence: 2, status: "complete", phase: "change_mapping", message: "已关联促销规则校验、测试和结算逻辑。" },
      { sequence: 3, status: "complete", phase: "risk_synthesis", message: "已生成需要人工确认的促销边界问题。" },
      { sequence: 4, status: "complete", phase: "complete", message: "示例结果已准备完成。" },
    ],
    requirements: [
      { requirementId: "REQ-001", statement: "促销规则可以使用结算单或订单层级条件来判断是否适用。", confidence: 0.9, basis: "explicit", acceptanceCriteria: ["结算单与订单条件能够识别符合资格的促销规则。"] },
      { requirementId: "REQ-002", statement: "商品目录规则不得与结算单或订单规则混用。", confidence: 0.9, basis: "explicit", acceptanceCriteria: ["混合配置会被拒绝或排除。"] },
      { requirementId: "REQ-003", statement: "新增条件后仍须保持既有折扣计算语义和奖励类型行为。", confidence: 0.85, basis: "explicit", acceptanceCriteria: ["折扣计算应符合既有的叠加、顺序与排除规则。"] },
    ],
    mapping: {
      claims: [
        { value: "创建促销规则时新增了结算单/订单条件相关的校验入口。", confidence: 0.9, basis: "explicit", evidenceIds: ["EV-HUNK-003"] },
        { value: "测试覆盖了规则类型混用与订单条件规则数量限制。", confidence: 0.9, basis: "explicit", evidenceIds: ["EV-HUNK-005"] },
        { value: "结算金额的基础计算区分了目录促销与整单折扣。", confidence: 0.85, basis: "inferred", evidenceIds: ["EV-HUNK-002"] },
      ],
      evidence: [PROMOTION_RULE_EVIDENCE, VALIDATION_EVIDENCE, CALCULATION_EVIDENCE],
      coverageStatus: "covered",
      omittedFiles: [],
    },
    focus: [
      { focusId: "FOCUS-001", statement: "确认结算单/订单条件不会错误依赖商品目录数据。", confidence: 0.9, basis: "explicit", evidenceIds: ["EV-HUNK-003"], reviewerQuestion: "结算单/订单条件的实现是否依赖了不应使用的商品目录数据？空结算单等边界情况如何处理？", counterEvidence: ["当前 Diff 未展示所有条件求值路径。"], reviewStatus: "not_assessable", attentionPriority: "P1", securitySeverity: "not_applicable" },
      { focusId: "FOCUS-002", statement: "确认不同类型的促销规则不能绕过互斥校验而被混用。", confidence: 0.9, basis: "explicit", evidenceIds: ["EV-HUNK-005"], reviewerQuestion: "是否存在能绕过规则类型隔离校验的路径，使商品目录规则与结算单/订单规则被意外混用？", counterEvidence: ["需要结合未展示的更新与导入入口进一步确认。"], reviewStatus: "not_assessable", attentionPriority: "P0", securitySeverity: "not_applicable" },
      { focusId: "FOCUS-003", statement: "确认条件切换后，奖励类型与折扣叠加规则仍保持一致。", confidence: 0.85, basis: "inferred", evidenceIds: ["EV-HUNK-002"], reviewerQuestion: "测试是否覆盖不同奖励类型和折扣叠加组合，确保促销从商品目录条件切换后不会改变既有计算语义？", counterEvidence: ["该片段只展示了基础计算职责，未覆盖全部组合。"], reviewStatus: "not_assessable", attentionPriority: "P1", securitySeverity: "not_applicable" },
    ],
    codeDerivedConstraints: [],
    trace: [{ sequence: 1, action: "final", toolName: null, reason: "公开示例使用预先生成的结果。", schemaValid: true, repairRetry: false, policyResult: "not_applicable", toolResultSummary: null }],
  },
}];

export function replayCaseFromHash(): ReplayCase | null {
  const match = window.location.hash.match(/^#replay\/([^/]+)$/);
  return match ? REPLAY_CASES.find((item) => item.id === decodeURIComponent(match[1])) ?? null : null;
}
