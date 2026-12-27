// 布局计算模块

// 计算切片布局
export const calculateLayout = (members) => {
  switch (parseInt(members)) {
    case 2:
      return [
        { x: 0, y: 0, width: 1, height: 0.5 },
        { x: 0, y: 0.5, width: 1, height: 0.5 }
      ];
    case 3:
      return [
        { x: 0.25, y: 0, width: 0.5, height: 0.5 }, // 顶部块
        { x: 0, y: 0.5, width: 0.5, height: 0.5 },  // 左下块
        { x: 0.5, y: 0.5, width: 0.5, height: 0.5 } // 右下块
      ];
    case 4:
      return [
        { x: 0, y: 0, width: 0.5, height: 0.5 },
        { x: 0.5, y: 0, width: 0.5, height: 0.5 },
        { x: 0, y: 0.5, width: 0.5, height: 0.5 },
        { x: 0.5, y: 0.5, width: 0.5, height: 0.5 }
      ];
    case 5:
    case 6:
    case 7:
    case 8:
    case 9: {
      // 每行居中，按完整三列计算，避免百分比取整导致接缝偏移。
      const count = Number(members);
      const rows = Math.ceil(count / 3);
      const firstRow = count - (rows - 1) * 3;
      return Array.from({ length: count }, (_, i) => {
        const index = i - firstRow;
        return {
          x: index < 0 ? (3 - firstRow + 2 * i) / 6 : (index % 3) / 3,
          y: index < 0 ? 0 : (1 + Math.floor(index / 3)) / rows,
          width: 1 / 3,
          height: 1 / rows
        };
      });
    }
    default:
      return [];
  }
}; 