from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, model_validator

class listingStatus(str, Enum):
    Draft = "draft"
    Published = "published"
    Rented = "rented"

class amenityCategory(str, Enum):
    Furniture = "furniture"
    Building = "building"
    Policy = "policy"

class amenityStatus(str, Enum):
    Working = "working"
    Broken = "broken"
    Unavailable = "unavailable"

class validationStatus(str, Enum):
    Pass = "pass"
    Fail = "fail"

### Dữ liệu thô nhận từ NestJS

class rawListingInput(BaseModel):
    rawText: str = Field(
        ...,
        min_length=20,
        max_length=1000,
        description="Mô tả thô từ chủ nhà, chưa được xử lý bởi AI agent",
        examples=[
            # Ví dụ 1: Đầy đủ thông tin nhưng viết lộn xộn (Lý tưởng để test AI)
            "Cho thuê gấp căn hộ Landmark 81 tầng 30, diện tích 75m2, 2pn 2wc. "
            "Nhà full nội thất xịn: máy lạnh, tủ lạnh, tivi, sofa da. "
            "Giá thuê 25tr/tháng cọc 2 tháng. Chung cư có hồ bơi, gym, bảo vệ 24/7. "
            "Lưu ý không cho nuôi thú cưng, ưu tiên hộ gia đình thuê lâu dài.",

            # Ví dụ 2: Viết tắt nhiều, phong cách "sale" bất động sản
            "CHCC Kingdom 101 Q10. 50m2 1PN+ 1WC lầu cao view Quận 1 cực đẹp. "
            "Giá 16tr/th còn tl. Nội thất cơ bản: bếp, máy lạnh, rèm. "
            "Tiện ích: gym, hồ bơi tràn bờ, công viên. Nhà trống vào ở ngay. LH 090xxxxxx",

            # Ví dụ 3: Viết dài dòng, kể lể (Kiểm tra khả năng lọc nhiễu của AI)
            "Chào các bạn, mình cần cho thuê căn hộ chính chủ tại Vinhomes Grand Park. "
            "Căn của mình là căn góc nên rất thoáng, diện tích khoảng 60 mét vuông. "
            "Có 2 phòng ngủ, 1 phòng khách. Mình đã làm lại toàn bộ nội thất gỗ rất ấm cúng. "
            "Trong tòa nhà có sẵn siêu thị Winmart ở tầng trệt, hầm để xe rộng rãi. "
            "Giá mình mong muốn là 8.5 triệu mỗi tháng. Bạn nào thiện chí thì inbox mình nhé.",

            # Ví dụ 4: Thiếu thông tin (Để test logic chuyển sang trạng thái Draft)
            "Cho thuê căn hộ giá rẻ ở Bình Thạnh, nhà mới sạch sẽ, an ninh tốt. "
            "Ai cần liên hệ trực tiếp để xem nhà."
        ])
    
    owner_id: str = Field(
        ...,
        description="UUID của chủ nhà — khớp với User.id trong database"
    )
    
    db_apartment_data: Optional[dict] = Field(
        None,
        description=(
            "Dữ liệu gốc của căn hộ từ bảng Apartment trong DB. "
            "NestJS gửi kèm để Agent có thể đối soát thông tin từ rawText. "
            "Cấu trúc: {id, owner_id, room_number, floor, area, note, createdAt, updatedAt}. "
            "Ví dụ: {'id': 'uuid-xxx', 'room_number': 'A1204', 'floor': 15, 'area': 71.5, 'note': 'Góc, view hồ'}. "
            "Trường area là DECIMAL(5,2) → khớp với area_m2 trích từ rawText. "
            "Nếu không có, Agent sẽ không thể xác minh dữ liệu (is_verified_by_db = False)."
        )
    )

class listingCoreOutput(BaseModel):
    title: str = Field(
        ...,
        min_length=10,
        max_length=100,
        description=(
            "Tiêu đề bài đăng chuẩn CEO, 60-100 ký tự tiếng việt"
            "Format: '[Loại] [Diện tích]m² [Quận] - [Điểm nổi bật]'. "
            "VD: 'Cho thuê căn hộ 72m² Bình Thạnh - Full nội thất, view hồ bơi'"
        )
    )
    description: str = Field(
        ...,
        min_length=100,
        description=(
            "Mô tả chi tiết đã chuẩn hoá, viết đúng chính tả, KHÔNG copy nguyên văn input. "
            "Cấu trúc 5 đoạn: "
            "1-Tổng quan căn hộ | 2-Nội thất & tiện nghi trong căn | "
            "3-Tiện ích toà nhà | 4-Vị trí & lân cận | 5-Chính sách & liên hệ"
        )
    )
    price_per_month: float = Field(
        ...,
        gt=0,
        description=(
            "Giá thuê mỗi tháng, đơn vị VND, kiểu số thực. "
            "Khớp với Listings.price_per_month DECIMAL(12,2). "
            "VD: 12000000.0 (tức 12 triệu đồng)"
        )
    )
    status: listingStatus = Field(
        ...,
        description=(
            "Published nếu score >= 70 VÀ có đủ: giá + diện tích + quận. "
            "Draft nếu thiếu bất kỳ trường bắt buộc nào."
        )
    )

class amenityItem(BaseModel):
    amenities_name: str = Field(
        ...,
        description=(
            "Tên tiện nghi chuẩn hoá, viết hoa chữ đầu. "
            "Khớp với Amenities.amenities_name. "
            "VD: 'Máy lạnh', 'Hồ bơi', 'Cho nuôi thú cưng'"
        )
    )
    category: amenityCategory = Field(
        ...,
        description=(
            "furniture = tiện nghi trong căn (máy lạnh, tủ lạnh...). "
            "building  = tiện ích toà nhà (hồ bơi, gym...). "
            "policy    = chính sách chủ nhà (cho nuôi thú, cho hút thuốc...)."
        )
    )

class apartmentMetaOutput(BaseModel):
    area_m2: Optional[float] = Field(
        None,
        gt=0,
        description="Diện tích m². Khớp với Apartment.area DECIMAL(5,2)."
    )
    floor: Optional[int] = Field(
        None,
        ge=1,
        description="Tầng. Khớp với Apartment.floor INT."
    )
    room_number: Optional[str] = Field(
        None,
        description=(
            "Số phòng / mã căn hộ nếu chủ nhà đề cập. "
            "Khớp với Apartment.room_number varchar. "
            "VD: 'A1204', 'Phòng 12'"
        )
    )
    note: Optional[str] = Field(
        None,
        description=(
            "Ghi chú thêm không thuộc các trường khác. "
            "Khớp với Apartment.note varchar. "
            "VD: 'Hướng Đông Nam, view trực diện hồ bơi'"
        )
    )
    amenities: list[amenityItem] = Field(
        default_factory=list,
        description=(
            "Toàn bộ tiện nghi trích xuất, đã phân loại theo category. "
            "Mỗi item → 1 row trong Amenities + 1 row trong Apartment_amenities. "
            "Gộp cả 3 loại: furniture, building, policy vào đây. "
            "VD: ["
            "  {amenities_name: 'Máy lạnh', category: 'furniture'}, "
            "  {amenities_name: 'Hồ bơi',   category: 'building'}, "
            "  {amenities_name: 'Cho nuôi thú cưng', category: 'policy'}"
            "]"
        )
    )

class ValidationOutput(BaseModel):
    status: validationStatus = Field(
        ...,
        description="PASS nếu thông tin khớp hoàn toàn với DB. FAIL nếu có sai lệch hoặc thiếu thông tin quan trọng."
    )
    score: int = Field(
        ...,
        ge=0,
        le=100,
        description=(
            "Điểm chất lượng tổng hợp 0-100. Bị trừ điểm nặng nếu thông tin sai lệch so với DB."
            "Thang điểm: giá (+30), diện tích (+25), quận (+20), "
            "số phòng ngủ/WC (+15), mô tả nội thất (+10)."
        )
    )
    data_conflicts: list[dict] = Field(
        default_factory=list,
        description=(
            "Danh sách các sai lệch dữ liệu phát hiện được. "
            "Ví dụ: [{'field': 'area', 'provided': 72, 'actual': 71, 'message': 'Diện tích không khớp'}]"
        )
    )
    is_verified_by_db: bool = Field(
        default=False,
        description="Xác nhận rằng tất cả thông số kỹ thuật (diện tích, tầng, phòng) đã khớp 100% với database."
    )
    missing_fields: list[str] = Field(
        default_factory=list,
        description="Trường bắt buộc còn thiếu. VD: ['Giá thuê', 'Diện tích']"
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Vấn đề phát hiện. VD: ['Giá thấp bất thường so với khu vực', 'Mô tả ngôn ngữ nhạy cảm']"
    )
    feedback_to_owner: Optional[str] = Field(
        None,
        description=(
            "Phản hồi thân thiện bằng tiếng Việt gửi chủ nhà khi status=Draft. "
            "Nêu rõ thiếu gì và tại sao thông tin đó quan trọng với người thuê. "
            "Null khi Published."
        )
    )

class listingVerifiedOutput(BaseModel):
    listing: listingCoreOutput
    apartment_meta: apartmentMetaOutput
    image_tags_suggested: list[str] = Field(
        default_factory=list,
        description=(
            "Nhãn ảnh gợi ý cho Vision AI xử lý ở bước upload ảnh. "
            "Dùng để pre-tag Listing_images khi chủ nhà tải ảnh lên. "
            "VD: ['phong_khach', 'phong_ngu', 'bep', 'ban_cong', 'ho_boi']"
        ),
    )
    validation: ValidationOutput

    @model_validator(mode="after")
    def sync_status_with_validation(self) -> listingVerifiedOutput:
        if self.validation.status == validationStatus.FAIL:
            self.listing.status = listingStatus.DRAFT
        return self

class VerifyListingResponse(BaseModel):
    success: bool
    data: Optional[listingVerifiedOutput] = None
    error: Optional[str] = None