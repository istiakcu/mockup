"use client";

import type { ReactElement } from "react";
import "konva/lib/shapes/Circle";
import "konva/lib/shapes/Line";
import "konva/lib/shapes/Rect";
import "konva/lib/shapes/Text";
import { Circle, Layer, Line, Rect, Stage, Text } from "react-konva/lib/ReactKonvaCore";

const stageWidth = 860;
const stageHeight = 560;
const quadPoints = [180, 120, 650, 100, 690, 420, 210, 450];

export function EditorStage() {
  return (
    <section className="rounded-2xl border border-line bg-panel p-4 shadow-2xl shadow-black/20">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-medium">Editor surface</h2>
          <p className="text-sm text-muted">
            Konva is used for manual quad placement only.
          </p>
        </div>
        <span className="rounded-full border border-line px-3 py-1 text-xs text-muted">
          V1 planar only
        </span>
      </div>

      <div className="overflow-hidden rounded-xl border border-line bg-canvas">
        <Stage width={stageWidth} height={stageHeight}>
          <Layer>
            <Rect width={stageWidth} height={stageHeight} fill="#0a0f17" />
            <Rect
              x={110}
              y={70}
              width={640}
              height={420}
              fill="#161f2d"
              stroke="#243247"
              cornerRadius={18}
            />
            <Line
              points={quadPoints}
              closed
              stroke="#79c4ff"
              strokeWidth={2}
              dash={[8, 6]}
            />
            {[180, 120, 650, 100, 690, 420, 210, 450].reduce<ReactElement[]>(
              (acc, value, index, values) => {
                if (index % 2 === 0) {
                  acc.push(
                    <Circle
                      key={`${value}-${values[index + 1]}`}
                      x={value}
                      y={values[index + 1]}
                      radius={7}
                      fill="#79c4ff"
                    />,
                  );
                }
                return acc;
              },
              [],
            )}
            <Text
              x={145}
              y={490}
              fill="#8ea0b7"
              fontSize={14}
              text="Manual placement drives the backend homography request."
            />
          </Layer>
        </Stage>
      </div>
    </section>
  );
}
